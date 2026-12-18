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
const input='master-round-7-business/assets/',dst='master-round-7-apartments/'
const read=k=>fs.readFileSync(dst+'build/'+k)
const data=JSON.parse(read('spec.json'))
const scene=d=>d.getRoot().listScenes()[0],roots=d=>scene(d).listChildren()
const pick=(d,k)=>d.getRoot().listNodes().find(n=>n.getName()===k)

async function pattern(k){
 let seed=4181
 const rnd=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296)
 const w=512,buf=Buffer.alloc(w*w*3)
 const tint=Array.from({length:256},()=>rnd()-.5)
 // Rounded river stones in a repeating 20 x 20 jittered grid.
 const stones=Array.from({length:400},()=>[rnd()*.68+.16,rnd()*.68+.16,rnd()])
 function stone(a,b){
  const u=a*20/w,v=b*20/w
  let nearest=10,second=10,light,tone
  for(let i=Math.floor(u)-1;i<=Math.floor(u)+1;i++)
   for(let j=Math.floor(v)-1;j<=Math.floor(v)+1;j++){
    const [x,y,c]=stones[((i+20)%20)*20+(j+20)%20],dx=u-i-x,dy=v-j-y
    const d=dx*dx+dy*dy
    if(d<nearest){second=nearest;nearest=d;light=.84-.18*(dx+dy);tone=114+102*c}
    else second=Math.min(second,d)
   }
  const edge=Math.max(0,Math.min(1,(Math.sqrt(second)-Math.sqrt(nearest))/.22))
  return (42+(tone*light-42)*Math.sqrt(edge))*(.91+rnd()*.18)
 }
 const colors=[[180,174,168],[194,185,171],[162,159,153],[169,161,157],[183,172,163],[185,179,170],[154,147,143],[175,170,162]]
 for(let i=0;i<w*w;i++){
  const x=i%w,y=i>>9,j=y>>5,a=(x+(j%2)*16)%512
  const cell=j*16+(a>>5),line=Math.min(a%32,y%32)
  const gravel=k==='Pebbles'
  if(gravel){const v=stone(x,y);buf[3*i]=v;buf[3*i+1]=v*.98;buf[3*i+2]=v*.96;continue}
  const f=(.94+rnd()*.12)*(line<1?.61:line<2?1.1:1)
  const color=colors[Math.floor(8*(.5+tint[cell]))]
  for(let j=0;j<3;j++)buf[i*3+j]=Math.min(255,color[j]*f)
 }
 return requireLib('sharp')(buf,{raw:{width:w,height:w,channels:3}}).png().toBuffer()
}
;(async()=>{
 const buf=fs.readFileSync(input+'Livingston.glb')
 assert.equal(sha(buf),'4d8541a32c1abfef40b0ae057d9e4f5b7f91708f90d006ff7f33a0b663120000')
 const doc=await io.readBinary(buf),buffer=doc.getRoot().listBuffers()[0],mats={}
 const report={base:sha(buf),changed:Object.keys(data.changed),added:Object.keys(data.added),preserved:[],retired:[]}
 const expected={}
 for(const obj of roots(doc)){
  const name=obj.getName()
  if(!data.changed[name]){expected[name]=fingerprint(obj);report.preserved.push(name)}
 }
 const old=k=>doc.getRoot().listMaterials().find(m=>m.getName()===k)
 mats.Turf=old('Lawn');mats.Beds=old('R7_Mulch')
 assert(mats.Turf&&mats.Beds)
 for(const k of ['Pavers','Pebbles','Fixtures']){
  const m=mats[k]=doc.createMaterial('CourtSite_'+k).setRoughnessFactor(.87).setMetallicFactor(0)
  if(k!=='Fixtures')m.setBaseColorTexture(doc.createTexture('Courts '+k).setImage(await pattern(k)).setMimeType('image/png'))
  else m.setDoubleSided(true)
 }
 for(const k of ['Brick','Concrete'])mats[k]=old('TillettSite_'+k)
 for(const [k,name] of Object.entries({Plaza:'Plaza_Plaza',Clay:'Plaza_Brick',Sand:'LucySite_Pale'})) {
  mats[k]=old(name);assert(mats[k],k)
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
  const ps=pick(doc,name).getMesh().listPrimitives();const list=Array.isArray(spec)?spec:[spec];assert.equal(ps.length,list.length);list.forEach((item,i)=>attrs(ps[i],item))
 }
 for(const [name,spec] of Object.entries(data.added)){
  assert(!pick(doc,name));const p=attrs(doc.createPrimitive().setMaterial(mats[spec.material]),spec)
  scene(doc).addChild(doc.createNode(name).setMesh(doc.createMesh(name).addPrimitive(p)).setExtras({layer:'Apartment grounds site',name}))
 }
 await doc.transform(prune(),unpartition())
 const bytes=await io.writeBinary(doc),out=await io.readBinary(bytes)
 for(const [k,h] of Object.entries(expected))assert.equal(fingerprint(pick(out,k)),h,k)

 assert.equal(Object.keys(expected).length,219-report.changed.length)
 const names=roots(out).map(n=>n.getName())
 assert.equal(new Set(names).size,names.length)
 report.buildings=names.filter(k=>k.startsWith('RUL_'));assert.equal(report.buildings.length,10)
 for(const k of report.buildings)assert.deepEqual(pick(out,k).getMatrix(),id)
 Object.assign(report,await check(bytes))
 for(const [k,v] of [['Livingston.glb',bytes],['assembly.json',JSON.stringify(report,null,2)]]){
  const file=dst+'assets/'+k;fs.writeFileSync(file+'.tmp',v);fs.renameSync(file+'.tmp',file)
 }
 console.log('Unchanged roots / retired roots',report.preserved.length,report.retired.length,report.triangles,report.issues)
})().catch(e=>{console.error(e.stack.slice(0,1100));process.exitCode=1})
