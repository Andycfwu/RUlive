// Verify the exact GLB embedded in the viewer and compare all four revised roots.
import {NodeIO} from '@gltf-transform/core';
import {ALL_EXTENSIONS} from '@gltf-transform/extensions';
import {createHash} from 'node:crypto';
import {readFileSync as read,writeFileSync as write} from 'node:fs';
import validator from 'gltf-validator';
import * as T from 'three';
import assert from 'node:assert/strict';
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS);
const json=p=>JSON.parse(read(p));
const dirs={A:'apartments-a',B:'apartments-b',C:'apartments-c',LSC:'student-center'};
const sha=b=>createHash('sha256').update(b).digest('hex');
const results={};
async function check(id,path) {
 const raw=read(path),doc=await io.readBinary(raw),root=doc.getRoot();
 const validation=await validator.validateBytes(new Uint8Array(raw));
 const {numErrors,numWarnings,numInfos,messages}=validation.issues;
 const {totalTriangleCount,drawCallCount}=validation.info;
 const edge=Math.max(...root.listTextures().map(t=>Math.max(...t.getSize())));
 const unprefixed=group=>group.map(n=>n.getName()).filter(n=>!n.startsWith('RUL_'+id+'_')&&n!=='RUL_'+id);
 results[id]={sha256:sha(raw),bytes:raw.length,triangles:totalTriangleCount,primitives:drawCallCount,
   maxTextureEdge:edge,materials:root.listMaterials().length,images:root.listTextures().length,
   embedded:root.listTextures().every(t=>!t.getURI()&&!!t.getImage()),
   numErrors,numWarnings,numInfos,codes:[...new Set(messages.map(m=>m.code))]};
 if(id!=='Master'){
   const roots=root.listScenes()[0].listChildren();
   assert.equal(roots.length,1);assert.equal(roots[0].getName(),'RUL_'+id);
   assert.deepEqual(roots[0].getMatrix(),new T.Matrix4().toArray());
   Object.assign(results[id],{unprefixedNodes:unprefixed(root.listNodes()),unprefixedMaterials:unprefixed(root.listMaterials()),
    budgetPass:edge<=2048&&totalTriangleCount<=100000&&raw.length<=10*1048576});
 }
 return root;
}
function geometry(node){
 const hash=createHash('sha256');
 node.traverse(n=>{
   hash.update(JSON.stringify([n.getName(),n.getWorldMatrix()]));
   for(const p of n.getMesh()?.listPrimitives()||[]){
     hash.update(p.getAttribute('POSITION').getArray());hash.update(p.getIndices().getArray());
   }
 });
 return hash.digest('hex');
}
const master=await check('Master','assets/RuLive-Master.glb');
const roots=master.listScenes()[0].listChildren();
for(const [id,dir] of Object.entries(dirs)){
 const root=await check(id,id==='LSC'?'../modeling/student-center/round-5/model.glb':id==='B'?'../modeling/apartments-b/round-4/model.glb':'../modeling/'+dir+'/round-3/model.glb');
 const matches=roots.filter(n=>n.getName()==='RUL_'+id);
 assert.equal(matches.length,1);
 results[id].masterGeometryMatches=geometry(matches[0])===geometry(root.listScenes()[0].listChildren()[0]);
}
const pictures=master.listTextures().map(t=>t.getImage());
const distinct=[...new Map(pictures.map(b=>[sha(b),b])).values()];
results.Master.duplicateImageBytes=pictures.reduce((a,b)=>a+b.byteLength,0)-distinct.reduce((a,b)=>a+b.byteLength,0);
results.Master.uniqueImageCount=distinct.length;
results.Master.htmlMatches=sha(Buffer.from(read('RuLive.html','utf8').match(/const MODEL_DATA="([^"]+)"/)[1],'base64'))===results.Master.sha256;
write('assets/export.json',JSON.stringify(results,null,2)+'\n');
function xy(u,v,lsc){
 const a=(lsc?36:36.4)*Math.PI/180,c=Math.cos(a),s=Math.sin(a);
 return [(lsc?29.32706944:65)+u*c+v*s,(lsc?217.62807059:4)+u*s-v*c];
}
for(const id of Object.keys(dirs)){
 const r=results[id];
 assert(r.budgetPass&&r.masterGeometryMatches&&r.embedded);
 assert.equal(r.numErrors+r.numWarnings,0);
}
assert(results.Master.htmlMatches&&results.Master.duplicateImageBytes===0);
assert.equal(results.Master.numErrors+results.Master.numWarnings,0);
// Index the actual world-space triangles in plan. Raycast only the cell at each probe.
function index(accept){
 const cells=new Map(),key=(x,z)=>x*1024+z;
 for(const root of roots.filter(o=>accept(o.getName())))root.traverse(n=>{
  const matrix=new T.Matrix4().fromArray(n.getWorldMatrix());
  for(const mesh of n.getMesh()?.listPrimitives()||[]){
   const a=mesh.getAttribute('POSITION').getArray(),i=mesh.getIndices().getArray();
   const points=Array.from({length:a.length/3},(_,j)=>new T.Vector3().fromArray(a,3*j).applyMatrix4(matrix));
   for(let j=0;j<i.length;j+=3){
    const p=points[i[j]],q=points[i[j+1]],r=points[i[j+2]],row={p,q,r,name:n.getName()};
    const hiX=Math.floor(Math.max(p.x,q.x,r.x)/3),hiZ=Math.floor(Math.max(p.z,q.z,r.z)/3);
    for(let x=Math.floor(Math.min(p.x,q.x,r.x)/3);x<=hiX;x++)
    for(let z=Math.floor(Math.min(p.z,q.z,r.z)/3);z<=hiZ;z++){
      const k=key(x,z);if(!cells.has(k))cells.set(k,[]);cells.get(k).push(row);
    }
   }
  }
 });
 const pt=new T.Vector3();
 return (x,z,from=39,up=false)=>{
   const dir=up?1:-1;
   const ray=new T.Ray(new T.Vector3(x,from-35,z),new T.Vector3(0,dir,0));
   let best=null;
   for(const {p,q,r,name} of cells.get(key(Math.floor(x/3),Math.floor(z/3)))||[]){
     if(!ray.intersectTriangle(p,q,r,false,pt))continue;
     const h=pt.y+35;
     if(!best||dir*(h-best.h)<0)best={h,name};
   }
   assert(best,'no hit at '+[x,z]);return best;
 };
}
const ground=index(name=>/^(Terrain|Paths|Streets) \/|Passage floor$/.test(name));
const facade=index(name=>/^RUL_(LSC|A|B|C)$/.test(name));
function csv(path){
 const [header,...rows]=read(path,'utf8').trim().split(/\r?\n/);
 const keys=header.split(',');
 return rows.map(row=>Object.fromEntries(row.split(',').map((s,k)=>[keys[k],isNaN(+s)?s:+s])));
}
const samples=[];
function probe(group,label,pos,expected){
 const [x,z]=pos,{h,name}=ground(x,z);
 samples.push({group,label,x,z,h,name,expected,mm:1000*(h-expected)});
 return h;
}
const en=r=>[r.E-155235,187849-r.N];
for(const r of csv('../master-round-3/sources/paving.csv'))probe('A strips',r.strip+' '+r.station+' '+r.boundary,en(r),r.match_NAVD88);
for(const r of csv('../modeling/apartments-a/round-3/joints.csv'))probe('A joints',r.station,en(r),r.match_NAVD88);
for(const r of csv('../modeling/apartments-a/round-3/contact.csv')){
 const h=probe('A contact',r.part,en(r),r.grade_m);
 assert(r.top_m-h>.021);
}
const clearance=[];
for(const v of [-93,-91.4,-72.95,-71.98]){
 for(const u of [-136,-134,-132,-129,-122,-115,-110.5,-109,-108.5]){
   const pos=xy(u,v),{h,name}=ground(...pos);
   if(u===-122)clearance.push({v,h,name,clearance:facade(...pos,h+.1,true).h-h});
   assert(name.startsWith('Paths /'),'unconnected passage at '+[u,v]);
 }
}
for(const r of csv('../modeling/apartments-b/thresholds.csv')){
 const pos=xy(r.u_m,r.v_m);
 probe('B lips',r.pair+' '+r.station,pos,r.lip_grade_m);
}
for(const r of csv('../modeling/apartments-c/round-3/contact.csv'))probe('C contact',r.door+' '+r.side,xy(r.u,r.v),r.site);
for(const r of csv('../master-round-3/sources/landing.csv'))probe('LSC landing',r.line+' '+r.order,en(r),r.target_H);
for(const r of csv('../master-round-3/sources/stations.csv')){
 if(r.station==='end_wall_out')probe('LSC drain',r.station+' '+r.d,en(r),r.target_H);
}
for(const file of ['stations','approach','grade']){
 for (const r of csv('../modeling/student-center/round-4/'+file+'.csv')){
  const group=file==='stations'?r.name.split('_')[0]:file;
  const h=probe('LSC '+group,r.name+' '+r.x+'/'+r.d,en(r),r.target_H);
  if(file==='stations')assert.equal(samples.at(-1).name,'Paths / Student Center plazas');
  if(r.name==='Street_pair1_center'){
   const [x,z]=en(r),q=[x+.59167034,z-.80618001],g=ground(...q).h;
   clearance.push({label:r.name,h:g,clearance:facade(...q,g+.2,true).h-g});
  }
 }
}
for(const [file,key] of [['apron','proposed_H'],['stations','trial_H']]){
 for (const r of csv('../modeling/student-center/round-5/'+file+'.csv')){
  if(file==='stations'&&(!r.name.startsWith('crossing')||r.outward_m>.1))continue;
  probe('LSC new '+file,r.name+' '+r.axis+' '+r.outward_m,en(r),r[key]);
  assert.equal(samples.at(-1).name,'Paths / 4160 crossing apron');
 }
}
const summary={clearance};
for(const group of new Set(samples.map(s=>s.group))){
 const g=samples.filter(s=>s.group===group).sort((a,b)=>Math.abs(b.mm)-Math.abs(a.mm));
 const worst=g[0];
 summary[group]={count:g.length,maxAbsMM:Math.abs(worst.mm),station:worst.label,surfaces:[...new Set(g.map(s=>s.name))]};
 console.log(group,g.length,worst.label,worst.mm.toFixed(3),summary[group].surfaces);
}
console.log(clearance);
write('assets/grades.json',JSON.stringify(summary,null,2)+'\n');
write('assets/grades.csv',[Object.keys(samples[0]),...samples.map(s=>Object.values(s).map(v=>typeof v==='number'?v.toFixed(6):v))].map(a=>a.join(',')).join('\n')+'\n');
assert(clearance.slice(0,4).every(c=>c.clearance>4.3));
assert(clearance.at(-1).clearance>2.6);
for(const item of samples){
 assert(!item.name.endsWith('/ Datum'));
 if(item.group==='A joints'||item.group==='A strips'){
    assert(item.name.startsWith('Paths /'));
    // The new grades bridge the former drop to the plaza, only near the eastern join.
    const a=36.4*Math.PI/180,u=(item.x-65)*Math.cos(a)+(item.z-4)*Math.sin(a);
    if(u < -110.501)assert(Math.abs(item.mm)<.02);
    assert(Math.abs(item.mm)<90);
 }
 if(item.group.startsWith('LSC'))assert(Math.abs(item.mm)<.5);
 if(item.group==='B lips'||item.group==='C contact')assert(Math.abs(item.mm)<.01);
}
