// Confirm that every shared mesh from Round 2 and every unrelated B mesh survived.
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
const meta=json('assets/export.json'),inputs=json('sources/revisions.json');
const base='../master-round-2/assets/RuLive-Master.glb';
assert.equal(sha(read(base)),json('assets/checks.json').base);
assert.equal(sha(read('../master/assets/RuLive-Master.glb')),json('../master/audit/export.json').Master.sha256);
report.viewer=sha(read('RuLive.html'));
report.master=sha(read(current));
assert.equal(report.master,json('rear/contacts.json').master);
assert.equal(report.master,json('audit/handoff/cameras.json').model);
assert.equal(report.master,meta.Master.sha256);
for(const [id,path] of Object.entries({A:'apartments-a',B:'apartments-b',C:'apartments-c',LSC:'student-center'})){
 const file='../modeling/'+path+'/round-3/'+(id==='B'?'candidate/':'')+'model.glb';
 assert.equal(inputs[id],sha(read(file)));
 assert(meta[id].masterGeometryMatches&&meta[id].budgetPass);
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
const old=await index(base),now=await index(current),site=[];
for(const [name,hash] of old)if(!name.startsWith('RUL_')){
 assert.equal(now.get(name),hash,name);
 site.push(name);
}
report.sharedMeshesPreserved=site.length;
report.newSiteMeshes=[...now.keys()].filter(n=>!old.has(n)&&!n.startsWith('RUL_'));
assert.equal(report.newSiteMeshes.length,5);
const source=await index('../modeling/apartments-b/round-3/candidate/model.glb');
const expected=['RUL_B_Mass_B_Joyce_Kilmer','RUL_B_Mass_B_Upper_wings','RUL_B_Court_Glazing','RUL_B_Facade_B_Window_groups','RUL_B_Facade_B_Recess'];
report.editedOrRemovedB=[...source.keys()].filter(n=>now.get(n)!==source.get(n));
assert.deepEqual(report.editedOrRemovedB.slice().sort(),expected.sort());
report.otherBMeshesPreserved=source.size-expected.length;
const names=[];
for(const f of ['audit/cameras.json','audit/views.json']){
 const row=json(f);assert.deepEqual(row.errors,[]);
 const before=json(f.includes('views')?'audit/baseline.json':'../master-round-2/audit/cameras.json');
 for(const [key,cam] of Object.entries(row.results)){
   for(const item of ['eye','target','fov'])assert.deepEqual(cam[item],before.results[key][item]);
   names.push(key);
 }
}
report.matched=new Set(names).size;assert.equal(report.matched,46);
for(const file of ['desktop','mobile']){
 const results=json('assets/'+file+'.json');
 assert.equal(results.shots.length,27);assert.equal(results.controls,'passed');assert.deepEqual(results.errors,[]);
}
assert.deepEqual(json('assets/touch.json').errors,[]);
assert.equal(json('assets/touch.json').tour.length,9);
for(const row of json('audit/controls.json')){assert.equal(row.count,46);assert.deepEqual(row.errors,[])}
console.log(report);
write('assets/preservation.json',JSON.stringify(report,null,2)+'\n');
