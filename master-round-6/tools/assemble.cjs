const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
process.chdir(path.join(__dirname,'..'))
const dep=k=>require(path.resolve('../master-round-5/node_modules',k))
const io=new (dep('@gltf-transform/core').NodeIO)().registerExtensions(dep('@gltf-transform/extensions').ALL_EXTENSIONS)
const {mergeDocuments,prune,unpartition}=dep('@gltf-transform/functions')
const sha=buf=>require('node:crypto').createHash('sha256').update(buf).digest('hex')
const id=[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1]
const scene=doc=>doc.getRoot().listScenes()[0]
const find=(doc,k)=>scene(doc).listChildren().filter(n=>n.getName()===k)
const models={DIN:'dining-commons/round-3',TILLETT:'tillett-hall/round-3',CARR:'carr-library/round-1',LSH:'lucy-stone-hall/round-1',BRIDGE:'dining-commons/round-3/bridge'}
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
;(async()=>{
 const base=fs.readFileSync('../master-round-6-east/assets/Livingston-fit.glb')
 assert.equal(sha(base),'efe5215b07467be025b26fa032778ee10a8d3b1cf9c0a73018f78e0b29c95377')
 const doc=await io.readBinary(base),log={base:sha(base),files:{}},expected=new Map()
 for(const n of scene(doc).listChildren()){
  if(['RUL_DIN','RUL_TILLETT'].includes(n.getName()))n.dispose()
  else expected.set(n.getName(),finger(n))
 }
 log.preserved=expected.size
 for(const [slug,folder] of Object.entries(models)){
  const key='RUL_'+slug,file='../modeling/'+folder+'/model.glb',buf=fs.readFileSync(file)
  const src=await io.readBinary(buf),n=scene(src).listChildren()[0]
  assert.equal(scene(src).listChildren().length,1);assert.equal(n.getName(),key);assert.deepEqual(n.getMatrix(),id);assert(!expected.has(key))
  const issues=(await dep('gltf-validator').validateBytes(buf)).issues
  assert.equal(issues.numErrors+issues.numWarnings,0)
  log.files[key]={file,sha256:sha(buf),bytes:buf.length,issues}
  if(slug==='BRIDGE'){fs.writeFileSync('assets/Bridge-study.glb',buf);continue}
  expected.set(key,finger(n))
  const map=mergeDocuments(doc,src);map.get(scene(src)).dispose();scene(doc).addChild(map.get(n))
 }
 await doc.transform(prune(),unpartition())
 const buf=await io.writeBinary(doc),re=await io.readBinary(buf)
 assert.equal(scene(re).listChildren().length,expected.size)
 for(const [key,digest] of expected){
  const ns=find(re,key);assert.equal(ns.length,1,key);assert.equal(finger(ns[0]),digest,key)
  if(key.startsWith('RUL_'))assert.deepEqual(ns[0].getMatrix(),id)
 }
 log.buildings=scene(re).listChildren().map(n=>n.getName()).filter(n=>n.startsWith('RUL_'))
 assert.equal(log.buildings.length,10);assert(!find(re,'RUL_BRIDGE').length)
 const v=await dep('gltf-validator').validateBytes(buf)
 Object.assign(log,{sha256:sha(buf),bytes:buf.length,triangles:v.info.totalTriangleCount,issues:v.issues})
 console.log(log.buildings,log.preserved,log.triangles,log.issues)
 assert.equal(v.issues.numErrors+v.issues.numWarnings,0)
 fs.writeFileSync('assets/Livingston.glb',buf)
 fs.writeFileSync('assets/assembly.json',JSON.stringify(log,null,2))
})().catch(e=>{console.error(e.stack.slice(0,400));process.exitCode=1})
