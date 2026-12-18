import {NodeIO,getBounds} from '@gltf-transform/core';
import {ALL_EXTENSIONS} from '@gltf-transform/extensions';
import {BufferGeometry,BufferAttribute} from "three";
import {mergeDocuments,prune,unpartition} from '@gltf-transform/functions';
import {readFileSync,writeFileSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import assert from 'node:assert/strict';
import validator from 'gltf-validator';
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS);
const base='../phase-3a/assets/Livingston-Plaza.glb';
const doc=await io.read(base), root=doc.getRoot(),scene=root.listScenes()[0];
const removed=[],bounds={},edge=[];
const bList=readFileSync('../modeling/apartments-b/replacement.csv','utf8').split(/\r?\n/).filter(s=>s.startsWith('replace,')).map(s=>s.split(',')[1]);
for(const n of scene.listChildren()){
  const name=n.getName();
  if(name==='Terrain / Cut edge'){
    const [x,y,z]=n.getTranslation();
    for(const prim of n.getMesh().listPrimitives()){
      const pos=prim.getAttribute('POSITION').getArray();
      for(let i=0;i<pos.length;i+=3)if(Math.abs(pos[i+2]+z-149)<.001&&pos[i+1]+y>-5.39)edge.push([pos[i]+x,pos[i+1]+y]);
    }
  }
  if(/^Footprints /.test(name)||bList.includes(name)||(/^(Mass|Facade) [AC] /.test(name)&&name!=='Facade C / Passage floor')){
    removed.push(name);n.dispose();
  }
}
assert.equal(bList.length,26);
assert.equal(removed.length,64);
assert(edge.length>1);
writeFileSync('build/edge.json',JSON.stringify(edge));
execFileSync(process.env.SURFACE_PY||'../phase-2/build/env/bin/python',['tools/surface.py'],{stdio:'inherit'});
const [points,idx]=JSON.parse(readFileSync('build/surface.json'));
const attr=(type,data)=>doc.createAccessor().setType(type).setArray(data).setBuffer(root.listBuffers()[0]);
const prim=doc.createPrimitive().setAttribute('POSITION',attr('VEC3',new Float32Array(points.flat())))
.setIndices(attr('SCALAR',new Uint16Array(idx))).setMaterial(root.listMaterials().find(m=>m.getName()==='Meadow'));
scene.addChild(doc.createNode('Terrain / Student Center').setExtras({layer:'Terrain'}).setMesh(doc.createMesh().addPrimitive(prim)));
for(const [id,dir] of Object.entries({A:'apartments-a',B:'apartments-b',C:'apartments-c',LSC:'student-center'})){
  const src=await io.read('../modeling/'+dir+'/model.glb');
  const srcScene=src.getRoot().listScenes()[0], [original]=srcScene.listChildren();
  assert.equal(original.getName(),'RUL_'+id);
  const map=mergeDocuments(doc,src),n=map.get(original);
  map.get(srcScene).dispose();
  n.setExtras({...n.getExtras(),layer:'Building',building:id});
  scene.addChild(n);bounds[id]=getBounds(original);
}
scene.setName('RuLive Livingston');
await doc.transform(prune());
// Compute per-vertex texture axes for indexed normal-mapped surfaces.
for (const mesh of root.listMeshes()) for(const part of mesh.listPrimitives()){
  if(!part.getMaterial()?.getNormalTexture() || part.getAttribute('TANGENT')) continue;
  const g=new BufferGeometry();
  for(const [key,semantic] of Object.entries({position:'POSITION',normal:'NORMAL',uv:'TEXCOORD_0'})){
    const a=part.getAttribute(semantic);
    g.setAttribute(key,new BufferAttribute(a.getArray(),a.getElementSize()));
  }
  g.setIndex(new BufferAttribute(part.getIndices().getArray(),1));
  g.computeTangents();
  part.setAttribute('TANGENT',attr('VEC4',g.attributes.tangent.array));
}
await doc.transform(prune(),unpartition());
const out='assets/RuLive-Master.glb';
await io.write(out,doc);
const loaded=await io.read(out);
assert.equal(loaded.getRoot().listScenes().length,1);
const nodes=loaded.getRoot().listNodes();
for(const [id,box] of Object.entries(bounds))assert.deepEqual(getBounds(nodes.find(n=>n.getName()==='RUL_'+id)),box);
for(const k of ['B','C'])assert(nodes.some(n=>n.getName()==='Facade '+k+' / Passage floor'));
const check=await validator.validateBytes(new Uint8Array(readFileSync(out)));
writeFileSync('assets/checks.json',JSON.stringify({removed,bounds,issues:check.issues,stats:check.info},null,2));
console.log(check.issues.numErrors,check.issues.numWarnings,check.info.totalTriangleCount);
assert.equal(check.issues.numErrors,0);
// Keep the optional GIS overlay out of standalone exports.
const gis=await io.read(base);
for(const n of gis.getRoot().listNodes())if(!n.getName().startsWith('Footprints /'))n.dispose();
await gis.transform(prune());
await io.write('assets/footprints.glb',gis);
