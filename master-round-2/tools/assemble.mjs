import {NodeIO,PropertyType,getBounds} from '@gltf-transform/core';
import {ALL_EXTENSIONS} from '@gltf-transform/extensions';
import {dedup,mergeDocuments,prune,unpartition} from '@gltf-transform/functions';
import {Color,BufferGeometry,BufferAttribute} from 'three';
import {readFileSync as read,writeFileSync as write,existsSync} from 'node:fs';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import validator from 'gltf-validator';
const hash=data=>createHash('sha256').update(data).digest('hex');
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS);
const original=read('../master/assets/RuLive-Master.glb');
const audit=JSON.parse(read('../master/audit/export.json'));
assert.equal(hash(original),audit.Master.sha256,'Round 1 master changed');
const doc=await io.readBinary(original),root=doc.getRoot(),scene=root.listScenes()[0];
const revision=existsSync('sources/revisions.json')?JSON.parse(read('sources/revisions.json')):{};
const metrics={base:hash(original),buildings:{},beforeImages:0,beforeImageBytes:0};
for(const [id,dir] of Object.entries({A:'apartments-a',B:'apartments-b',C:'apartments-c',LSC:'student-center'})){
  let n=scene.listChildren().find(x=>x.getName()==='RUL_'+id);
  if(revision[id]){
    const file=read('../modeling/'+dir+'/model.glb');
    assert.equal(hash(file),revision[id]);
    const src=await io.readBinary(file),s=src.getRoot().listScenes()[0];
    const input=s.listChildren()[0];
    assert.equal(s.listChildren().length,1);assert.equal(input.getName(),n.getName());
    assert.deepEqual(input.getMatrix(),n.getMatrix());
    const nodes=[];
    n.traverse(o=>nodes.push(o));nodes.reverse().forEach(o=>o.dispose());
    const map=mergeDocuments(doc,src);
    n=map.get(input);map.get(s).dispose();
    n.setExtras({...n.getExtras(),layer:'Building',building:id});
    scene.addChild(n);
  }
  metrics.buildings[id]={revision:revision[id]?2:1,source:revision[id]||audit[id].sha256,bounds:getBounds(n)};
}
for(const n of scene.listChildren())if(['Terrain / Student Center','Terrain / Unclassified ground','Trees / Crowns','Trees review / Crowns'].includes(n.getName()))n.dispose();
const mat=new Map(root.listMaterials().map(m=>[m.getName(),m]));
for(const [key,c] of Object.entries({Crown:0xffffff,Asphalt:0x696f75,Stripe:0xf2f2ed,CurbSouth:0xd4d0c5,WalkSouth:0xffffff,Piazza:0xffffff,ApronSouth:0xacaea9})){
 const m=doc.createMaterial(key).setBaseColorFactor([...new Color(c).toArray(),1]).setRoughnessFactor(.91).setMetallicFactor(0);
 if(['Piazza','WalkSouth'].includes(key))m.setBaseColorTexture(doc.createTexture(key).setImage(read('build/'+key+'.jpg')).setMimeType('image/jpeg'));
 if(key==='CurbSouth')m.setDoubleSided(true);
 mat.set(key,m);
}
mat.set('GrassSouth',mat.get('Lawn'));
const attr=(type,data)=>doc.createAccessor().setType(type).setArray(data).setBuffer(root.listBuffers()[0]);
function uv(p,period){
 const a=36.4*Math.PI/180,c=Math.cos(a),s=Math.sin(a);
 const arr=new Float32Array(p.length*2/3);
 for(let i=0,j=0;i<p.length;i+=3){
    arr[j++]=(p[i]*c+p[i+2]*s)/period;
    arr[j++]=(p[i+2]*c-p[i]*s)/period;
 }
 return attr('VEC2',arr);
}
for(const item of JSON.parse(read('build/patches.json'))){
 const p=new Float32Array(Uint8Array.from(read(item.file+'.xyz')).buffer);
 let indices=new Uint32Array(Uint8Array.from(read(item.file+'.idx')).buffer);
 if(p.length/3<65535)indices=new Uint16Array(indices);
 assert(mat.has(item.material));
 const prim=doc.createPrimitive().setAttribute('POSITION',attr('VEC3',p))
 .setIndices(attr('SCALAR',indices)).setMaterial(mat.get(item.material));
 if(item.color)prim.setAttribute('COLOR_0',attr('VEC3',Uint8Array.from(read(item.file+'.rgb'))).setNormalized(true));
 if(['Piazza','WalkSouth'].includes(item.material))prim.setAttribute('TEXCOORD_0',uv(p.map((v,i)=>v+item.origin[i%3]),item.material==='Piazza'?1.8:5.2));
 const g=new BufferGeometry().setAttribute('position',new BufferAttribute(p,3)).setIndex(new BufferAttribute(indices,1));
 g.computeVertexNormals();
 const normals=g.attributes.normal;
 for(let i=0;i<normals.count;i++)if(normals.getX(i)**2+normals.getY(i)**2+normals.getZ(i)**2<.5)normals.setXYZ(i,0,1,0);
 prim.setAttribute('NORMAL',attr('VEC3',normals.array));
 const n=doc.createNode(item.name).setTranslation(item.origin).setExtras({layer:item.layer}).setMesh(doc.createMesh(item.name).addPrimitive(prim));
 scene.addChild(n);
}
// Preserve existing pavement levels and use the same texture scale across passage boundaries.
for(const n of scene.listChildren())if(['Paths / Walks and forecourts','Facade B / Passage floor','Facade C / Passage floor'].includes(n.getName())){
 for(const prim of n.getMesh().listPrimitives()){
   const offset=n.getTranslation(),v=prim.getAttribute('POSITION').getArray().map((x,i)=>x+offset[i%3]);
   prim.setAttribute('TEXCOORD_0',uv(v,5.2)).setMaterial(mat.get('WalkSouth'));
 }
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
