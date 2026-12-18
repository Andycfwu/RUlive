const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
process.chdir(path.join(__dirname,'..'))
const dep=k=>require(path.resolve('../../../master-round-5/node_modules',k))
const io=new (dep('@gltf-transform/core').NodeIO)().registerExtensions(dep('@gltf-transform/extensions').ALL_EXTENSIONS)
const {mergeDocuments,prune,unpartition}=dep('@gltf-transform/functions')
const sha=buf=>require('node:crypto').createHash('sha256').update(buf).digest('hex')
const id=[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1]
const scene=doc=>doc.getRoot().listScenes()[0]
const find=(doc,k)=>scene(doc).listChildren().filter(n=>n.getName()===k)
const finger=node=>{
 const h=require('crypto').createHash('sha256')
 node.traverse(n=>{
  h.update(JSON.stringify([n.getName(),n.getMatrix()]))
  for(const p of n.getMesh()?.listPrimitives()||[]){
   h.update(p.getMaterial()?.getName()||'')
   for(const a of [...p.listSemantics().sort().map(t=>p.getAttribute(t)),p.getIndices()])if(a)h.update(a.getArray())
  }
 })
 return h.digest('hex')
}
;(async()=>{
 const [key,previous]=process.argv.slice(2),dir='../../../master-round-6/assets/'
 const base=fs.readFileSync(dir+'Livingston.glb'),manifest=JSON.parse(fs.readFileSync(dir+'assembly.json'))
 assert.equal(sha(base),'95fcadf882cd198bf98718c92e4d79c800131e8dad7d67a9c332fd499fa06eac')
 assert.equal(sha(base),manifest.sha256)
 const doc=await io.readBinary(base),prior=fs.readFileSync('../'+previous+'/model.glb')
 const old=await io.readBinary(prior),[orig]=find(doc,key)
 assert.equal(find(doc,key).length,1)
 const origPrint=finger(orig),priorPrint=finger(find(old,key)[0])
 console.log('host',sha(base),'prior',sha(prior),'integrated',origPrint,'standalone',priorPrint)
 assert.equal(origPrint,priorPrint)
 const expected=new Map(scene(doc).listChildren().map(n=>[n.getName(),finger(n)]))
 const file=fs.readFileSync('model.glb'),src=await io.readBinary(file),[root]=scene(src).listChildren()
 assert.equal(scene(src).listChildren().length,1);assert.equal(root.getName(),key);assert.deepEqual(root.getMatrix(),id)
 const val=dep('gltf-validator')
 async function check(buf){
  const r=await val.validateBytes(new Uint8Array(buf))
  console.log(sha(buf),buf.length,r.validatorVersion,r.info.totalTriangleCount,r.info.materialCount,r.issues.numErrors,r.issues.numWarnings,r.issues.numInfos)
  if(r.issues.numWarnings+r.issues.numErrors)throw Error(JSON.stringify(r.issues.messages.slice(0,3)))
 }
 await check(file)
 expected.set(key,finger(root)); orig.dispose()
 const map=mergeDocuments(doc,src);map.get(scene(src)).dispose();scene(doc).addChild(map.get(root))
 await doc.transform(prune(),unpartition())
 const buf=await io.writeBinary(doc),re=await io.readBinary(buf)
 assert.equal(scene(re).listChildren().length,expected.size)
 for(const [k,h] of expected){const ns=find(re,k);assert.equal(ns.length,1);assert.equal(finger(ns[0]),h,k)}
 assert.equal(find(re,'RUL_BRIDGE').length,0);assert.deepEqual(find(re,key)[0].getMatrix(),id)
 console.log('identical other roots',expected.size-1,'identity replacement',key)
 await check(buf)
 fs.writeFileSync('.work/comparison.glb',buf)
})().catch(e=>{console.error(e);process.exitCode=1})
