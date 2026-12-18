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
const original=read('../master-round-4-lsc/assets/RuLive-Master.glb');
const audit=JSON.parse(read('../master-round-4-lsc/assets/export.json'));
assert.equal(hash(original),audit.Master.sha256,'Round 4 master changed');
const doc=await io.readBinary(original),root=doc.getRoot(),scene=root.listScenes()[0];
const previous=JSON.parse(read('../master-round-4-lsc/assets/checks.json'));
assert.equal(previous.sha256,hash(original));
const metrics={base:hash(original),buildings:previous.buildings};
const file=read('../modeling/student-center/round-5/model.glb');
assert.equal(hash(file),'29d45252be22364777678af236f9d6bc58e7acadd28dd8b602e782c4271604e1');
assert.equal(hash(original),'478285bdcb79f16e6a7151b7637a4042195fef78e345c6d9a40d1b4ff55d0cf6');
assert.equal(metrics.buildings.LSC.source,hash(read('../modeling/student-center/round-4/model.glb')));
let n=scene.listChildren().find(x=>x.getName()==='RUL_LSC');
const src=await io.readBinary(file),s=src.getRoot().listScenes()[0];
const input=s.listChildren()[0];
assert.equal(s.listChildren().length,1);assert.equal(input.getName(),n.getName());
assert.deepEqual(input.getMatrix(),n.getMatrix());
assert.deepEqual(input.getMatrix(),new Matrix4().toArray());
const metadata=n.getExtras();
const nodes=[];
n.traverse(o=>nodes.push(o));nodes.reverse().forEach(o=>o.dispose());
const map=mergeDocuments(doc,src);
n=map.get(input);map.get(s).dispose();
n.setExtras(metadata);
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
const brick='Paths / 4160 crossing apron';
assert(!scene.listChildren().some(n=>n.getName()===brick));
const mat=root.listMaterials().find(m=>m.getName()==='Piazza');
assert(mat);
scene.addChild(doc.createNode(brick).setExtras({layer:'Paths'}).setMesh(doc.createMesh(brick).addPrimitive(doc.createPrimitive().setMaterial(mat))));
for(const [name,data] of Object.entries(JSON.parse(read('build/ground.json')))){
 const matches=scene.listChildren().filter(node=>node.getName()===name);
 assert.equal(matches.length,1);
 setMesh(matches[0].getMesh().listPrimitives()[0],data);
}
metrics.buildings.LSC={revision:5,source:hash(file),bounds:getBounds(n)};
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
