import {NodeIO,PropertyType,getBounds} from '@gltf-transform/core';
import {ALL_EXTENSIONS} from '@gltf-transform/extensions';
import {dedup,mergeDocuments,prune,unpartition} from '@gltf-transform/functions';
import {Matrix4} from 'three';
import {readFileSync as read,writeFileSync as write} from 'node:fs';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import validator from 'gltf-validator';
const hash=data=>createHash('sha256').update(data).digest('hex');
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS);
const original=read('../master-round-4/assets/RuLive-Master.glb');
const audit=JSON.parse(read('../master-round-4/assets/export.json'));
assert.equal(hash(original),audit.Master.sha256,'Round 4 master changed');
const doc=await io.readBinary(original),root=doc.getRoot(),scene=root.listScenes()[0];
const previous=JSON.parse(read('../master-round-4/assets/checks.json'));
assert.equal(previous.sha256,hash(original));
const metrics={base:hash(original),buildings:previous.buildings};
const file=read('../modeling/student-center/round-4/model.glb');
assert.equal(hash(file),'8993032bf60f0b38d7e0ba5ae057da9ded90d40dc9919fcdc2d07d93e0b525d0');
assert.equal(hash(original),'650267472cfdf5a28c075fb321f1f7b2beac57cb8eed23ae9d023e311d2a5f1a');
assert.equal(metrics.buildings.LSC.source,hash(read('../modeling/student-center/round-3/model.glb')));
let n=scene.listChildren().find(x=>x.getName()==='RUL_LSC');
const src=await io.readBinary(file),s=src.getRoot().listScenes()[0];
const input=s.listChildren()[0];
assert.equal(s.listChildren().length,1);assert.equal(input.getName(),n.getName());
assert.deepEqual(input.getMatrix(),n.getMatrix());
assert.deepEqual(input.getMatrix(),new Matrix4().toArray());
const nodes=[];
n.traverse(o=>nodes.push(o));nodes.reverse().forEach(o=>o.dispose());
const map=mergeDocuments(doc,src);
n=map.get(input);map.get(s).dispose();
n.setExtras({...n.getExtras(),layer:'Building',building:'LSC'});
scene.addChild(n);
const extents=getBounds(n);
metrics.maxBoundsDeltaM=Math.max(...['min','max'].flatMap(k=>extents[k].map((v,i)=>Math.abs(v-metrics.buildings.LSC.bounds[k][i]))));
const acc=(type,array)=>doc.createAccessor().setType(type).setArray(array).setBuffer(root.listBuffers()[0]);
function setMesh(prim,data){
 for (const k of ['POSITION','NORMAL','TEXCOORD_0']) if(data[k])
  prim.setAttribute(k,acc(k==='TEXCOORD_0'?'VEC2':'VEC3',new Float32Array(data[k])));
 assert(data.POSITION.length/3<65536);
 prim.setIndices(acc('SCALAR',new Uint16Array(data.indices)));
}
for(const [name,data] of Object.entries(JSON.parse(read('build/ground.json')))){
 const matches=scene.listChildren().filter(node=>node.getName()===name);
 assert.equal(matches.length,1);
 setMesh(matches[0].getMesh().listPrimitives()[0],data);
}
import {addStreetFurniture} from './street.mjs';
addStreetFurniture(doc,scene,setMesh,read('../modeling/student-center/round-4/site.csv','utf8'));

metrics.buildings.LSC={revision:4,source:hash(file),bounds:getBounds(n)};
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
