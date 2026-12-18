import {NodeIO,PropertyType,getBounds} from '@gltf-transform/core';
import {ALL_EXTENSIONS} from '@gltf-transform/extensions';
import {dedup,mergeDocuments,prune,unpartition} from '@gltf-transform/functions';
import {Matrix4,BufferGeometry,BufferAttribute} from 'three';
import {readFileSync as read,writeFileSync as write} from 'node:fs';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import validator from 'gltf-validator';
const hash=data=>createHash('sha256').update(data).digest('hex');
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS);
const original=read('../master-round-2/assets/RuLive-Master.glb');
const audit=JSON.parse(read('../master-round-2/assets/export.json'));
assert.equal(hash(original),audit.Master.sha256,'Round 2 master changed');
const doc=await io.readBinary(original),root=doc.getRoot(),scene=root.listScenes()[0];
const revision=JSON.parse(read('sources/revisions.json'));
const detail=JSON.parse(read('rear/geometry.json'));
assert.equal(detail.input,revision.B);
revision.B=detail.sha256;
const metrics={base:hash(original),buildings:{},beforeImages:0,beforeImageBytes:0};
for(const [id,dir] of Object.entries({A:'apartments-a',B:'apartments-b',C:'apartments-c',LSC:'student-center'})){
  let n=scene.listChildren().find(x=>x.getName()==='RUL_'+id);
  {
    const file=read(id==='B'?'rear/model.glb':'../modeling/'+dir+'/round-3/model.glb');
    assert.equal(hash(file),revision[id]);
    const src=await io.readBinary(file),s=src.getRoot().listScenes()[0];
    const input=s.listChildren()[0];
    assert.equal(s.listChildren().length,1);assert.equal(input.getName(),n.getName());
    assert.deepEqual(input.getMatrix(),n.getMatrix());
    assert.deepEqual(input.getMatrix(),new Matrix4().toArray());
    const nodes=[];
    n.traverse(o=>nodes.push(o));nodes.reverse().forEach(o=>o.dispose());
    const map=mergeDocuments(doc,src);
    n=map.get(input);map.get(s).dispose();
    n.setExtras({...n.getExtras(),layer:'Building',building:id});
    scene.addChild(n);
  }
  metrics.buildings[id]={revision:3,source:revision[id],bounds:getBounds(n)};
}
// Install only B's new exterior walks. Reuse the existing concrete at its original scale.
const walk=root.listMaterials().find(m=>m.getName()==='WalkSouth');
const acc=(kind,array)=>doc.createAccessor().setType(kind).setArray(array).setBuffer(root.listBuffers()[0]);
for(const {name,p,i} of JSON.parse(read('build/paths.json'))){
 const v=new Float32Array(p.flat()),idx=new Uint16Array(i);
 const g=new BufferGeometry().setAttribute('position',new BufferAttribute(v,3)).setIndex(new BufferAttribute(idx,1));
 g.computeVertexNormals();
 const a=36.4*Math.PI/180,c=Math.cos(a),s=Math.sin(a);
 const uv=p.flatMap(([x,y,z])=>[(x*c+z*s)/5.2,(z*c-x*s)/5.2]);
 const prim=doc.createPrimitive().setAttribute('POSITION',acc('VEC3',v)).setAttribute('NORMAL',acc('VEC3',g.attributes.normal.array))
  .setAttribute('TEXCOORD_0',acc('VEC2',new Float32Array(uv))).setMaterial(walk).setIndices(acc('SCALAR',idx));
 scene.addChild(doc.createNode(name).setExtras({layer:'Paths'}).setMesh(doc.createMesh(name).addPrimitive(prim)));
}
await doc.transform(prune());
function textureBytes(){return root.listTextures().reduce((a,t)=>a+t.getImage().byteLength,0)}
metrics.beforeImages=root.listTextures().length;metrics.beforeImageBytes=textureBytes();
await doc.transform(dedup({propertyTypes:[PropertyType.TEXTURE,PropertyType.ACCESSOR]}),unpartition());
metrics.afterImages=root.listTextures().length;metrics.afterImageBytes=textureBytes();
const bytes=await io.writeBinary(doc);
const check=await validator.validateBytes(bytes);
console.log('Validation',check.issues.numErrors,check.issues.numWarnings,check.issues.messages.slice(0,3));
assert.equal(check.issues.numErrors,0);
assert.equal(check.issues.numWarnings,0);
const saved=(await io.readBinary(bytes)).getRoot();
for(const [id,b] of Object.entries(metrics.buildings)){
 const nodes=saved.listNodes().filter(n=>n.getName()==='RUL_'+id);
 assert.equal(nodes.length,1);
 assert.deepEqual(getBounds(nodes[0]),b.bounds);
}
metrics.sha256=hash(bytes);metrics.bytes=bytes.length;
metrics.stats=check.info;metrics.issues=check.issues;
write('assets/RuLive-Master.glb',bytes);
write('assets/checks.json',JSON.stringify(metrics,null,2)+'\n');
console.log(bytes.length,check.info.totalTriangleCount,metrics.beforeImages,metrics.afterImages,metrics.beforeImageBytes-metrics.afterImageBytes);
