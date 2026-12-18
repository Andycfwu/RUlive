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
const input='master-round-7-combined/assets/',dst='master-round-7-beck/'
const read=k=>fs.readFileSync(dst+'build/'+k)
const data=JSON.parse(read('spec.json'))
const scene=d=>d.getRoot().listScenes()[0],roots=d=>scene(d).listChildren()
const pick=(d,k)=>d.getRoot().listNodes().find(n=>n.getName()===k)
const palette={Reeds:'b59353',Straw:'d3ae69',Leaves:'79513a',Ochre:'ad7549',Sill:'c8c2b5',Metal:'64615e',Frame:'453f39',Bar:'7e7c74',Edge:'bfbeb9',Disc:'dfdbd4',
 Lip:'847c6d',Shoe:'635346',Riser:'a79c8e',Dark:'39332e',Lamp:'e0d6c0',Rail:'c8c5bb',Conduit:'96928a',Joint:'70675b',Mat:'272626',Groove:'363534',Drain:'935d3d'}
const stone={Landing:[180,172,158],Tread:[176,169,159],Top:[186,178,163],Ramp:[178,170,155],Curb:[149,142,125],Stone:[201,192,170]}
async function aggregate(kind){
 // Deterministic fine and coarse aggregate, mottling and occasional pits.
 let seed=4145,rand=()=>((seed=(1664525*seed+1013904223)>>>0)/4294967296)
 const w=kind==='Ramp'?1024:512,b=Buffer.alloc(w*w*3)
 const grid=n=>{const a=Array.from({length:n*n},()=>rand()-.5)
  return (x,y)=>{
   const i=x*n/w,j=y*n/w,u=i%1,v=j%1,X=i|0,Y=j|0
   const f=(s,t)=>a[((Y+t)%n)*n+(X+s)%n]
   return (1-v)*((1-u)*f(0,0)+u*f(1,0))+v*((1-u)*f(0,1)+u*f(1,1))
  }}
 const soft=grid(w/64),grain=grid(Math.round(w/11)),pits=grid(Math.round(w/3)),streak=grid(Math.round(w/16))
 const near=(d,r)=>Math.exp(-Math.abs(d)/r)
 for(let i=0;i<w*w;i++){
  const x=i%w,y=Math.floor(i/w)
  let shade=1+soft(x,y)*.15+grain(x,y)*.092+pits(x,y)*.19+(rand()-.5)*.24-(rand()<.044?rand()*.52:0)
  // Approximate the worn edging visible in 0978 and 0980. Do not bake sunlight.
  if(kind==='Ramp'){
   const s=8.6+10*x/w,d=2.32+10*y/w
   const wall=Math.min(Math.abs(s-8.90),Math.abs(d-11.96),s>11.92?Math.abs(d-4.43):d>4.43?11.94-s:5,
    d<10.37?Math.abs(s-10.44):5,s>10.44?Math.abs(d-2.92):5)
   shade*=.90-.32*near(wall,.095)+streak(x,y*.13)*.19
  }else if(kind==='Landing'){
   const s=7.2+3.9*x/w,d=3.9*y/w-.18
   const wall=Math.min(s-7.4,Math.abs(d),10.912-s,s<8.9||s>10.44?2.52-d:2)
   shade*=.92-.32*near(wall,.11)-.12*near(Math.hypot(s-8.68,d-1.24),.43)
  }else if(kind==='Tread'){
   const d=2.8*y/w-.1
   shade*=.94-.28*near(Math.min(d,2.52-d),.20)
  }
  for(let j=0;j<3;j++)b[i*3+j]=Math.min(255,shade*stone[kind][j])
 }
 return requireLib('sharp')(b,{raw:{width:w,height:w,channels:3}}).jpeg({quality:89}).toBuffer()
}
;(async()=>{
 const buf=fs.readFileSync(input+'Livingston.glb')
 assert.equal(sha(buf),'c5e4035f13b7fd52424d1da0c06db5b8cdc53d376063ae84658164af27135653')
 const doc=await io.readBinary(buf),buffer=doc.getRoot().listBuffers()[0],mats={}
 const report={base:sha(buf),changed:[...Object.keys(data.changed),'RUL_BECK_BusinessDoor'],added:Object.keys(data.added),preserved:[],beckPreserved:[]}
 const expected={}
 for(const obj of roots(doc)){
  const name=obj.getName()
  if(name==='RUL_BECK'){
   for(const n of obj.listChildren())if(n.getName()!=='RUL_BECK_BusinessDoor'){
    expected[n.getName()]=fingerprint(n);report.beckPreserved.push(n.getName())
   }
  }else if(!data.changed[name]){expected[name]=fingerprint(obj);report.preserved.push(name)}
 }
 const old=k=>doc.getRoot().listMaterials().find(m=>m.getName()===k)
 mats.Brick=old('RUL_BECK_Brick');mats.Turf=old('Lawn')
 assert(mats.Brick&&mats.Turf)
 for(const k of Object.keys({...palette,...stone})){
  const m=mats[k]=doc.createMaterial('BeckNW_'+k).setRoughnessFactor(.82).setMetallicFactor(0)
  if(stone[k])m.setBaseColorTexture(doc.createTexture(k).setImage(await aggregate(k)).setMimeType('image/jpeg'))
  else m.setBaseColorFactor([...Buffer.from(palette[k],'hex')].map(i=>(i/255)**2.2).concat(1))
  if(['Reeds','Straw','Leaves','Ochre'].includes(k))m.setDoubleSided(true)
  if(['Rail','Metal','Edge','Bar','Conduit'].includes(k))m.setMetallicFactor(.26).setRoughnessFactor(.48)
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
 const door=doc.createMesh('RUL_BECK_BusinessDoor')
 for(const [k,spec] of Object.entries(data.door))door.addPrimitive(attrs(doc.createPrimitive().setMaterial(mats[k]),spec))
 pick(doc,'RUL_BECK_BusinessDoor').setMesh(door)
 for(const [name,spec] of Object.entries(data.added)){
  assert(!pick(doc,name));const p=attrs(doc.createPrimitive().setMaterial(mats[spec.material]),spec)
  scene(doc).addChild(doc.createNode(name).setMesh(doc.createMesh(name).addPrimitive(p)).setExtras({layer:'Beck site',name}))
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
 console.log('Unchanged roots / other Beck components',report.preserved.length,report.beckPreserved.length,report.triangles,report.issues)
})().catch(e=>{console.error(e.stack.slice(0,1100));process.exitCode=1})
