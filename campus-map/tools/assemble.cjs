const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
process.chdir(path.resolve(__dirname,'../..'))
const requireLib=k=>require(path.resolve('master-round-5/node_modules',k))
const io=new (requireLib('@gltf-transform/core').NodeIO)().registerExtensions(requireLib('@gltf-transform/extensions').ALL_EXTENSIONS)
const {mergeDocuments,prune,unpartition}=requireLib('@gltf-transform/functions')
const sha=b=>require('node:crypto').createHash('sha256').update(b).digest('hex')
const dest=process.argv[2]||'master-round-7-combined'
const {base,models,beckCrown}=JSON.parse(fs.readFileSync(dest+'/inputs.json'))
const scene=d=>d.getRoot().listScenes()[0],roots=d=>scene(d).listChildren()
const id=[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1]
function fingerprint(n){
 const h=require('node:crypto').createHash('sha256')
 n.traverse(o=>{
  h.update(JSON.stringify([o.getName(),o.getMatrix(),o.getExtras(),o.listChildren().length]))
  for(const p of o.getMesh()?.listPrimitives()||[]){
   const m=p.getMaterial()
   h.update(JSON.stringify([m?.getName(),m?.getAlphaMode(),m?.getBaseColorFactor(),m?.getRoughnessFactor(),m?.getMetallicFactor(),p.getMode()]))
   for(const k of p.listSemantics().sort()){h.update(k);h.update(p.getAttribute(k).getArray())}
   if(p.getIndices())h.update(p.getIndices().getArray())
  }
 })
 return h.digest('hex')
}
async function check(b){
 const {info,issues}=await requireLib('gltf-validator').validateBytes(b)
 assert.equal(issues.numErrors+issues.numWarnings,0,JSON.stringify(issues.messages.slice(0,4)))
 return {sha256:sha(b),bytes:b.length,triangles:info.totalTriangleCount,issues}
}
// Only trim the two point positions on the wall side of the Beck canopy.
// Duplicated corners receive identical displacements. Preserve the stem.
function trim(node){
 const [x,,z]=node.getTranslation(),length=Math.hypot(17.299857,12.623864)
 const u=17.299857/length,v=12.623864/length
 const moved=new Set()
 for(const p of node.getMesh().listPrimitives()){
  const a=p.getAttribute('POSITION'),verts=a.getArray(),b=Array.from(verts)
  for(let i=0;i<b.length;i+=3){
   const e=b[i]+x+132.614123,n=249.270574-z-b[i+2]
   const along=e*u-n*v,depth=e*v+n*u
   if(along>4&&along<7&&depth<0&&depth>-.5){
    moved.add([b[i],b[i+1],b[i+2]].join(','))
    b[i]+=(.09-depth)*v;b[i+2]-=(.09-depth)*u
   }
  }
  if(!b.some((w,i)=>w!==verts[i]))continue
  p.setAttribute('POSITION',a.clone().setArray(new Float32Array(b)))
  const normals=new Float32Array(b.length),ix=p.getIndices().getArray()
  for(let j=0;j<ix.length;j+=3){
   const [i,k,l]=[ix[j]*3,ix[j+1]*3,ix[j+2]*3]
   const [a,c,d]=[0,1,2].map(t=>b[k+t]-b[i+t]),[e,f,g]=[0,1,2].map(t=>b[l+t]-b[i+t])
   const norm=[c*g-d*f,d*e-a*g,a*f-c*e]
   for(const r of [i,k,l])norm.forEach((w,t)=>normals[r+t]+=w)
  }
  const old=p.getAttribute('NORMAL'),nn=old.getArray().slice()
  for(let i=0;i<b.length;i+=3){
   if(verts[i]===b[i]&&verts[i+2]===b[i+2])continue
   const mag=Math.hypot(...normals.subarray(i,i+3));assert(mag>0)
   for(let t=0;t<3;t++)nn[i+t]=normals[i+t]/mag
  }
  p.setAttribute('NORMAL',old.clone().setArray(nn))
 }
 assert.equal(moved.size,2)
 return [...moved]
}
;(async()=>{
 const bytes=fs.readFileSync(base+'/assets/Livingston.glb'),doc=await io.readBinary(bytes)
 assert.equal(sha(bytes),JSON.parse(fs.readFileSync(base+'/assets/assembly.json')).sha256)
 const report={base:sha(bytes),files:{},preserved:[],changed:[],fingerprints:{}}
 const extras={},expected=new Map()
 for(const n of roots(doc)){
  const k=n.getName()
  if(models[k]){
   assert.equal(extras[k],undefined);extras[k]=n.getExtras();n.dispose();continue
  }
  assert(!k.startsWith('RUL_'))
  if(beckCrown&&k==='Trees / Crowns'){report.crown=trim(n);report.changed.push(k)}
  else report.preserved.push(k)
  expected.set(k,fingerprint(n))
 }
 let link
 for(const [name,[idNo,dir]] of Object.entries(models)){
  const folder='modeling/'+dir,file=folder+'/model.glb',data=fs.readFileSync(file)
  assert(fs.readFileSync(folder+'/HANDOFF.md','utf8').includes(sha(data)),file)
  const source=await io.readBinary(data),[root]=roots(source)
  assert.equal(roots(source).length,1);assert.equal(root.getName(),name);assert.deepEqual(root.getMatrix(),id)
  report.files[name]={id:idNo,file,...await check(data)}
  if(name==='RUL_BRIDGE'){link=data;continue}
  assert(Object.hasOwn(extras,name));root.setExtras({...extras[name],...root.getExtras(),building:name.slice(4),layer:'Building',rutgers_id:idNo})
  expected.set(name,fingerprint(root))
  const table=mergeDocuments(doc,source)
  table.get(scene(source)).dispose();scene(doc).addChild(table.get(root))
 }
 await doc.transform(prune(),unpartition())
 const buf=await io.writeBinary(doc),re=await io.readBinary(buf)
 assert.equal(roots(re).length,expected.size)
 for(const n of roots(re)){
  const key=n.getName(),sig=fingerprint(n)
  assert.equal(expected.get(key),sig,key);expected.delete(key)
  report.fingerprints[key]=sig
  if(key.startsWith('RUL_'))assert.deepEqual(n.getMatrix(),id)
 }
 assert.equal(expected.size,0)
 report.buildings=Object.keys(report.fingerprints).filter(k=>k.startsWith('RUL_'))
 assert.equal(report.buildings.length,10);assert(!report.buildings.includes('RUL_BRIDGE'))
 Object.assign(report,await check(buf))
 fs.mkdirSync(dest+'/assets',{recursive:true})
 for(const [fn,data] of [['Livingston.glb',buf],['Bridge-study.glb',link],['assembly.json',JSON.stringify(report,null,2)]]){
  let out=dest+'/assets/'+fn
  fs.writeFileSync(out+'.tmp',data);fs.renameSync(out+'.tmp',out)
 }
 console.log(report.buildings,report.preserved.length,report.triangles,report.issues)
})().catch(e=>{console.error(e.stack.slice(0,800));process.exitCode=1})
