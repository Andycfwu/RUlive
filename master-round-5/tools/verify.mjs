// Confirm that the new LSC matches the handoff and changes are confined to the site work.
import {NodeIO} from '@gltf-transform/core';
import {ALL_EXTENSIONS} from '@gltf-transform/extensions';
import {readFileSync as read,writeFileSync as write} from 'node:fs';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS);
const sha=b=>createHash('sha256').update(b).digest('hex');
const json=f=>JSON.parse(read(f));
const report={};
const current='assets/RuLive-Master.glb';
const meta=json('assets/export.json'),checks=json('assets/checks.json');
const base='../master-round-4-lsc/assets/RuLive-Master.glb';
const source='../modeling/student-center/round-5/model.glb';
assert.equal(sha(read(base)),checks.base);
report.viewer=sha(read('RuLive.html'));
report.master=sha(read(current));
assert.equal(report.master,json('assets/contacts.json').master);
assert.equal(report.master,checks.sha256);
assert.equal(report.master,meta.Master.sha256);
assert(meta.Master.htmlMatches && !meta.Master.numErrors && !meta.Master.numWarnings);
for(const id of ['A','B','C','LSC']){
 assert.equal(checks.buildings[id].source,meta[id].sha256);
 assert(meta[id].masterGeometryMatches && meta[id].budgetPass && !meta[id].numErrors && !meta[id].numWarnings);
}
const index=async file=>{
 const root=(await io.read(file)).getRoot();
 const signatures=new Map();
 for(const n of root.listNodes().filter(n=>n.getMesh())){
   const h=createHash('sha256').update(JSON.stringify(n.getWorldMatrix()));
   for(const p of n.getMesh().listPrimitives()){
     h.update(p.getMaterial()?.getName()||'');h.update(p.getIndices().getArray());
     for(const k of p.listSemantics().sort())h.update(k).update(p.getAttribute(k).getArray());
   }
   assert(!signatures.has(n.getName()),n.getName());
   signatures.set(n.getName(),h.digest('hex'));
 }
 return signatures;
};
const old=await index(base),now=await index(current),b=await index(source);
const edited=['Terrain / South Walkways','Terrain / South Lawns'];
const props=[...now.keys()].filter(k=>k.startsWith('Furniture / 4160 '));
assert.equal(props.length,11);
const unchanged=[...old.keys()].filter(k=>!k.startsWith('RUL_LSC_')&&!edited.includes(k));
for(const k of unchanged)assert.equal(now.get(k),old.get(k),k);
for(const k of edited)assert(now.has(k)&&old.has(k)&&now.get(k)!==old.get(k));
for(const [k,v] of b)assert.equal(now.get(k),v,k);
assert.deepEqual([...now.keys()].sort(),[...unchanged,...edited,...b.keys(),"Paths / 4160 crossing apron"].sort());
report.preservedSiteMeshes=unchanged.filter(n=>!n.startsWith('RUL_')).length;
report.otherBuildingMeshes=unchanged.length-report.preservedSiteMeshes;
report.replacementMeshes=b.size;
report.edited=edited;report.furniture=props;
assert.equal(b.size,33);
const before=json('audit/baseline.json'),after=json('audit/views.json');
assert.deepEqual(before.errors,[]);assert.deepEqual(after.errors,[]);
for(const [key,cam] of Object.entries(after.results)){
 for(const item of ['eye','target','fov'])assert.deepEqual(cam[item],before.results[key][item]);
}
report.matched=Object.keys(after.results).length;
assert.equal(report.matched,20);
for(const device of ['desktop','mobile']){
 const test=json('assets/'+device+'.json');
 assert.deepEqual(test.errors,[]);assert.equal(test.controls,'passed');
}
for(const test of json('audit/controls.json')){
 assert.equal(test.count,20);assert.deepEqual(test.errors,[]);
}
console.log(report);
write('assets/preservation.json',JSON.stringify(report,null,2)+'\n');
