const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
process.chdir(path.resolve(__dirname,'../..'))
const requireLib=k=>require(path.resolve('master-round-5/node_modules',k))
const io=new (requireLib('@gltf-transform/core').NodeIO)().registerExtensions(requireLib('@gltf-transform/extensions').ALL_EXTENSIONS)
const {prune,unpartition,copyToDocument}=requireLib('@gltf-transform/functions')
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
   for(const t of [m?.getBaseColorTexture(),m?.getNormalTexture(),m?.getMetallicRoughnessTexture()])if(t)h.update(t.getImage())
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
const input='master-round-7-carr/assets/',dst='master-round-7-tillett/'
const read=k=>fs.readFileSync(dst+'build/'+k)
const data=JSON.parse(read('spec.json'))
const scene=d=>d.getRoot().listScenes()[0],roots=d=>scene(d).listChildren()
const pick=(d,k)=>d.getRoot().listNodes().find(n=>n.getName()===k)

async function pattern(k){
 let seed=4146
 const rnd=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296)
 const w=512,buf=Buffer.alloc(w*w*3)
 const tint=Array.from({length:256},()=>rnd()-.5)
 const colors={Brick:[159,127,108],Concrete:[180,173,162],Walk:[190,183,172]}
 for(let i=0;i<w*w;i++){
  const x=i%w,y=i>>9
  let line,cell
  if(k==='Brick'){
   const j=y>>5,a=(x+(j%2)*32)%512
   line=Math.min(a%64,y%32);cell=j*8+(a>>6)
  }else{
   line=Math.min(x%256,y%256);cell=Math.floor(x/256)+2*Math.floor(y/256)
  }
  const f=1+tint[cell]*(k==='Brick'?.18:.052)+(rnd()-.5)*.14-(rnd()<.023?rnd()*.38:0)
  for(let j=0;j<3;j++)buf[i*3+j]=Math.min(255,colors[k][j]*f*(line<1?.67:line<2?1.115:1))
 }
 return requireLib('sharp')(buf,{raw:{width:w,height:w,channels:3}}).png().toBuffer()
}
;(async()=>{
 const buf=fs.readFileSync(input+'Livingston.glb')
 assert.equal(sha(buf),'3afd2acb7f0ca14e08b087d3aede70d167c190fb7b8acfc8320499ed1752681e')
 const doc=await io.readBinary(buf),buffer=doc.getRoot().listBuffers()[0],mats={}
 const report={base:sha(buf),changed:Object.keys(data.changed),added:Object.keys(data.added),preserved:[],retired:[]}
 const expected={}
 for(const obj of roots(doc)){
  const name=obj.getName()
  if(name==='RUL_TILLETT'){
   report.retired.push(name);scene(doc).removeChild(obj)
  }else if(!data.changed[name]){expected[name]=fingerprint(obj);report.preserved.push(name)}
 }
 assert.deepEqual(report.retired,['RUL_TILLETT'])
 const file='modeling/tillett-hall/round-4/tower-fit/model.glb'
 const bytesIn=fs.readFileSync(file)
 report.tower=sha(bytesIn)
 assert.equal(report.tower,'208ade359c29e0b39cf9ef307561e32b8c60609bb8f92cf48060c3892dcd4790')
 const candidate=await io.readBinary(bytesIn)
 assert.equal(roots(candidate).length,1)
 const [tower]=roots(candidate)
 assert.equal(tower.getName(),'RUL_TILLETT');assert.deepEqual(tower.getMatrix(),id)
 scene(doc).addChild(copyToDocument(doc,candidate,[tower]).get(tower))
 const old=k=>doc.getRoot().listMaterials().find(m=>m.getName()===k)
 mats.Turf=old('Lawn');mats.Beds=old('R7_Mulch')
 assert(mats.Turf&&mats.Beds)
 for(const k of ['Brick','Concrete','Walk','Curb','Infill','Planting']){
  const m=mats[k]=doc.createMaterial('TillettSite_'+k).setRoughnessFactor(.87).setMetallicFactor(0)
  if(['Brick','Concrete','Walk'].includes(k))m.setBaseColorTexture(doc.createTexture('Tillett '+k).setImage(await pattern(k)).setMimeType('image/png'))
  else m.setDoubleSided(true)
  if(k==='Curb')m.setBaseColorFactor([.46,.422,.38,1])
  if(k==='Infill')m.setBaseColorFactor([.27,.25,.22,1])
 }
 const files={material:'Planting'}
 const attributes=require('./planting.cjs')(JSON.parse(read('plants.json')))
 attributes.indices=Uint32Array.from({length:attributes.POSITION.length/3},(_,i)=>i)
 for(const [k,a] of Object.entries(attributes)){
  const f='planting-'+k+'.bin';fs.writeFileSync(dst+'build/'+f,Buffer.from(a.buffer));files[k]=f
 }
 data.added['Tillett / Planting']=files;report.added.push('Tillett / Planting')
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
  scene(doc).addChild(doc.createNode(name).setMesh(doc.createMesh(name).addPrimitive(p)).setExtras({layer:'Tillett site',name}))
 }
 await doc.transform(prune(),unpartition())
 const bytes=await io.writeBinary(doc),out=await io.readBinary(bytes)
 for(const [k,h] of Object.entries(expected))assert.equal(fingerprint(pick(out,k)),h,k)
 assert.equal(fingerprint(tower),fingerprint(pick(out,'RUL_TILLETT')))
 assert.equal(Object.keys(expected).length,179)
 const names=roots(out).map(n=>n.getName())
 assert.equal(new Set(names).size,names.length)
 report.buildings=names.filter(k=>k.startsWith('RUL_'));assert.equal(report.buildings.length,10)
 for(const k of report.buildings)assert.deepEqual(pick(out,k).getMatrix(),id)
 Object.assign(report,await check(bytes))
 for(const [k,v] of [['Livingston.glb',bytes],['assembly.json',JSON.stringify(report,null,2)]]){
  const file=dst+'assets/'+k;fs.writeFileSync(file+'.tmp',v);fs.renameSync(file+'.tmp',file)
 }
 console.log('Unchanged roots / replaced buildings',report.preserved.length,report.retired.length,report.triangles,report.issues)
})().catch(e=>{console.error(e.stack.slice(0,1100));process.exitCode=1})
