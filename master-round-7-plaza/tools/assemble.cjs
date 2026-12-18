const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
process.chdir(path.join(__dirname,'..'))
const dep=k=>require(path.resolve('../master-round-5/node_modules',k))
const io=new (dep('@gltf-transform/core').NodeIO)().registerExtensions(dep('@gltf-transform/extensions').ALL_EXTENSIONS)
const {prune,unpartition}=dep('@gltf-transform/functions')
const sha=buf=>require('node:crypto').createHash('sha256').update(buf).digest('hex')
const scene=doc=>doc.getRoot().listScenes()[0]
const find=(doc,k)=>scene(doc).listChildren().filter(n=>n.getName()===k)
const finger=node=>{
 const h=require('crypto').createHash('sha256')
 node.traverse(n=>{
  h.update(JSON.stringify([n.getName(),n.getMatrix()]))
  for(const p of n.getMesh()?.listPrimitives()||[]){
   h.update(p.getMaterial()?.getName()||'')
   for(const a of [...p.listAttributes(),p.getIndices()])if(a)h.update(a.getArray())
  }
 })
 return h.digest('hex')
}
const input='../master-round-7/assets/Livingston.glb'
const get=k=>JSON.parse(fs.readFileSync('build/'+k+'.json'))
const layers={...get('ground'),...get('props')}
async function pattern(kind){
 let seed=724
 function rand(){seed=seed*16807%2147483647;return seed/2147483647}
 const w=512,buf=Buffer.alloc(w*w*3),mul=['Soil','Aggregate'].includes(kind),brick=kind==='Brick'
 const base=kind==='Hatch'?[82,103,93]:kind==='Aggregate'?[171,161,144]:kind==='Radial'?[189,178,159]:mul?[86,63,47]:brick?[163,125,104]:[192,185,170]
 const rng=Array.from({length:1024},()=>rand()-.5)
 for(let y=0;y<w;y++)for(let x=0;x<w;x++){
  let i=x>>5,j=y>>5,dir=((i>>1)+(j>>1))%2
  const z=brick?(dir?i+16*(j&~1):(i&~1)+j*16):Math.floor(x/128)+Math.floor(y/128)*4
  let l=1+rng[z]*(brick?.25:.075)+(rand()-.5)*(mul?.4:.11)
  if(!mul){
   const a=x%(brick?(dir?32:64):128),b=y%(brick?(dir?64:32):128)
   if(!a||!b)l*=brick?.65:.71
   else if(a===1||b===1)l*=1.1
  }else l+=rng[(x>>2)%32+32*((y>>2)%32)]*.33
  for(let c=0;c<3;c++)buf[3*(x+y*w)+c]=Math.max(0,Math.min(255,base[c]*l))
 }
 return await dep('sharp')(buf,{raw:{width:w,height:w,channels:3}}).png().toBuffer()
}
;(async()=>{
 const base=fs.readFileSync(input);assert.equal(sha(base),'0e378011b3b47d559bb25c00fb0a45d30e0c41f30d71d416ca0e4b5830465e5c')
 const doc=await io.readBinary(base),buffer=doc.getRoot().listBuffers()[0],expected=new Map(),mats={}
 const log={base:sha(base),modified:[],added:[]}
 const cafe=find(doc,'Furniture / Outdoor cafe')[0]
 for(const n of scene(doc).listChildren())if(!layers[n.getName()]&&n!==cafe)expected.set(n.getName(),finger(n))
 // Only the four southern A cafe groups. Preserve both other cafe runs.
 const [x,y,z]=cafe.getTranslation(),a=36.4*Math.PI/180
 let removed=0
 for(const p of cafe.getMesh().listPrimitives()){
  const coords=p.getAttribute('POSITION').getArray(),ix=p.getIndices().getArray(),out=[]
  for(let j=0;j<ix.length;j+=3){
   const local=k=>(coords[k*3]+x-65)*Math.sin(a)-(coords[k*3+2]+z-4)*Math.cos(a)
   if(local(ix[j])< -108){assert(local(ix[j+1])< -108&&local(ix[j+2])< -108);removed++}
   else out.push(ix[j],ix[j+1],ix[j+2])
  }
  assert(out.length);p.setIndices(doc.createAccessor().setBuffer(buffer).setType('SCALAR').setArray(new Uint32Array(out)))
 }
 assert(removed>0);log.removedCafeTriangles=removed;log.modified.push(cafe.getName())
 for(const [key,spec] of Object.entries(layers)){
  let n=find(doc,key)[0],p
  if(n){n.setTranslation([0,0,0]);assert.equal(n.getMesh().listPrimitives().length,1);p=n.getMesh().listPrimitives()[0];log.modified.push(key)}
  else{
   const k=spec.material
   if(!mats[k]){
    const m=doc.createMaterial('Plaza_'+k).setRoughnessFactor(.86).setMetallicFactor(0)
    if(['Brick','Plaza','Soil','Aggregate','Radial','Hatch'].includes(k))m.setBaseColorTexture(doc.createTexture(k).setImage(await pattern(k)).setMimeType('image/png'))
    if(k==='Planting')m.setDoubleSided(true)
    if(['Furnishings','Seating'].includes(k))m.setMetallicFactor(.16).setRoughnessFactor(.61)
    mats[k]=m
   }
   p=doc.createPrimitive().setMaterial(mats[k]);n=doc.createNode(key).setMesh(doc.createMesh(key).addPrimitive(p));scene(doc).addChild(n);log.added.push(key)
  }
  for(const [k,file] of Object.entries(spec)){
   if(k==='material')continue
   const ix=k==='indices',raw=fs.readFileSync('build/'+file),array=new (ix?Uint32Array:Float32Array)(raw.buffer,raw.byteOffset,raw.length/4)
   const a=doc.createAccessor().setBuffer(buffer).setType(ix?'SCALAR':k==='TEXCOORD_0'?'VEC2':'VEC3').setArray(array)
   if(ix)p.setIndices(a);else p.setAttribute(k,a)
  }
 }
 await doc.transform(prune(),unpartition())
 const buf=await io.writeBinary(doc),re=await io.readBinary(buf)
 for(const [name,d] of expected){assert.equal(find(re,name).length,1);assert.equal(finger(find(re,name)[0]),d,name)}
 log.unchanged=expected.size
 log.buildings=[...expected.keys()].filter(n=>n.startsWith('RUL_'));assert.equal(log.buildings.length,10)
 const v=await dep('gltf-validator').validateBytes(buf)
 Object.assign(log,{sha256:sha(buf),bytes:buf.length,triangles:v.info.totalTriangleCount,issues:v.issues})
 fs.writeFileSync('assets/assembly.json',JSON.stringify(log,null,2))
 console.log(log.unchanged,log.triangles,v.issues.numErrors,v.issues.numWarnings,v.issues.messages.slice(0,2))
 assert.equal(v.issues.numErrors+v.issues.numWarnings,0)
 fs.writeFileSync('assets/Livingston.glb',buf)
})().catch(e=>{console.error(e.stack.slice(0,400));process.exitCode=1})
