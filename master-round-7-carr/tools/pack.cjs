const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
process.chdir(path.resolve(__dirname,'../..'))
const requireLib=k=>require(path.resolve('master-round-5/node_modules',k))
const io=new (requireLib('@gltf-transform/core').NodeIO)().registerExtensions(requireLib('@gltf-transform/extensions').ALL_EXTENSIONS)
const {prune,unpartition}=requireLib('@gltf-transform/functions')
const sha=b=>require('node:crypto').createHash('sha256').update(b).digest('hex')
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
const input='master-round-7-beck/assets/',dst='master-round-7-carr/'
const read=k=>fs.readFileSync(dst+'build/'+k)
const data=JSON.parse(read('spec.json'))
const scene=d=>d.getRoot().listScenes()[0],roots=d=>scene(d).listChildren()
const pick=(d,k)=>d.getRoot().listNodes().find(n=>n.getName()===k)

async function pattern(k){
 let seed=4147
 const rnd=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296)
 const w=512,buf=Buffer.alloc(w*w*3)
 const tint=Array.from({length:256},()=>rnd()-.5)
 const colors={Brick:[166,138,128],Concrete:[189,180,165],Coping:[162,154,143],Band:[178,178,169],Border:[194,189,176]}
 for(let i=0;i<w*w;i++){
  const x=i%w,y=i>>9
  let line,cell
  if(k==='Brick'){
   // Orthogonal herringbone bonds, a 2:1 paver and a narrow bed joint.
   let a=x>>5,b=y>>5,u=x%32,v=y%32
   const n=(a-b+16)%4
   if(n===0||n===1){a=(a-n+16)%16;line=Math.min(u+32*n,63-u-32*n,v,31-v)}
   else{b=(b-3+n+16)%16;line=Math.min(v+32*(3-n),63-v-32*(3-n),u,31-u)}
   cell=a*16+b
  }else{
   const t=k==='Concrete'?256:128
   line=Math.min(x%t,y%t);cell=Math.floor(x/t)+4*Math.floor(y/t)
  }
  const f=1+tint[cell]*(k==='Brick'?.18:.052)+(rnd()-.5)*.14-(rnd()<.023?rnd()*.38:0)
  for(let j=0;j<3;j++)buf[i*3+j]=Math.min(255,colors[k][j]*f*(line<1?.67:line<2?1.115:1))
 }
 return requireLib('sharp')(buf,{raw:{width:w,height:w,channels:3}}).png().toBuffer()
}
;(async()=>{
 const buf=fs.readFileSync(input+'Livingston.glb')
 assert.equal(sha(buf),'5c39ba491997c1da9c8a9a582fd53a84c7cf0256654ed0f0a84f3c6043de1496')
 const doc=await io.readBinary(buf),buffer=doc.getRoot().listBuffers()[0],mats={}
 const report={base:sha(buf),changed:Object.keys(data.changed),added:Object.keys(data.added),preserved:[],retired:[]}
 const expected={}
 for(const obj of roots(doc)){
  const name=obj.getName()
  if(name.startsWith('Site7 / carr ')){
   report.retired.push(name);scene(doc).removeChild(obj)
  }else if(!data.changed[name]){expected[name]=fingerprint(obj);report.preserved.push(name)}
 }
 assert.equal(report.retired.length,5)
 const old=k=>doc.getRoot().listMaterials().find(m=>m.getName()===k)
 mats.Turf=old('Lawn');mats.Soil=old('R7_Mulch')
 assert(mats.Turf&&mats.Soil)
 for(const k of ['Brick','Coping','Concrete','Band','Border','Seating','Entry','Lamp','Sculpture','Planting']){
  const m=mats[k]=doc.createMaterial('CarrSite_'+k).setRoughnessFactor(.82).setMetallicFactor(0)
  if(['Brick','Coping','Concrete','Band','Border'].includes(k))m.setBaseColorTexture(doc.createTexture('Carr '+k).setImage(await pattern(k)).setMimeType('image/png'))
  else if(k==='Planting')m.setDoubleSided(true)
  else if(k==='Sculpture')m.setMetallicFactor(.34).setRoughnessFactor(.52)
  else m.setMetallicFactor(.15).setRoughnessFactor(.58)
 }
 function attrs(p,spec){
  for(const [k,f] of Object.entries(spec)){
   if(k==='material')continue
   const bytes=read(f),A=k==='indices'?Uint32Array:Float32Array
   const acc=doc.createAccessor().setBuffer(buffer).setType(({indices:'SCALAR',TEXCOORD_0:'VEC2',TANGENT:'VEC4'})[k]||'VEC3')
    .setArray(new A(bytes.buffer,bytes.byteOffset,bytes.length/4))
   if(k==='indices')p.setIndices(acc);else p.setAttribute(k,acc)
  }
  return p
 }
 for(const [name,spec] of Object.entries(data.changed)){
  const ps=pick(doc,name).getMesh().listPrimitives();assert.equal(ps.length,1);attrs(ps[0],spec)
 }
 for(const [name,spec] of Object.entries(data.added)){
  assert(!pick(doc,name));const p=attrs(doc.createPrimitive().setMaterial(mats[spec.material]),spec)
  scene(doc).addChild(doc.createNode(name).setMesh(doc.createMesh(name).addPrimitive(p)).setExtras({layer:'Carr site',name}))
 }
 await doc.transform(prune(),unpartition())
 const bytes=await io.writeBinary(doc),out=await io.readBinary(bytes)
 for(const [k,h] of Object.entries(expected))assert.equal(fingerprint(pick(out,k)),h,k)
 const names=roots(out).map(n=>n.getName())
 assert.equal(new Set(names).size,names.length)
 report.buildings=names.filter(k=>k.startsWith('RUL_'));assert.equal(report.buildings.length,10)
 for(const k of report.buildings)assert.deepEqual(pick(out,k).getMatrix(),id)
 Object.assign(report,await check(bytes))
 for(const [k,v] of [['Livingston.glb',bytes],['assembly.json',JSON.stringify(report,null,2)]]){
  const file=dst+'assets/'+k;fs.writeFileSync(file+'.tmp',v);fs.renameSync(file+'.tmp',file)
 }
 console.log('Unchanged roots / retired Carr components',report.preserved.length,report.retired.length,report.triangles,report.issues)
})().catch(e=>{console.error(e.stack.slice(0,1100));process.exitCode=1})
