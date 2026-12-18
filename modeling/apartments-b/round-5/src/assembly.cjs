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
   for(const a of [...p.listSemantics().sort().map(s=>p.getAttribute(s)),p.getIndices()])if(a)h.update(a.getArray())
  }
 })
 return h.digest('hex')
}
;(async()=>{
 const base=fs.readFileSync('.work/master.glb'),manifest=JSON.parse(fs.readFileSync('../../../master-round-6/assets/assembly.json'))
 const key=process.argv[2],prior=process.argv[3],report={key,base:sha(base)}
 assert.equal(report.base,manifest.sha256);assert.equal(report.base,'95fcadf882cd198bf98718c92e4d79c800131e8dad7d67a9c332fd499fa06eac')
 const doc=await io.readBinary(base),prev=await io.read(prior),old=find(doc,key)
 assert.equal(old.length,1);assert.deepEqual(old[0].getMatrix(),id)
 report.original=sha(fs.readFileSync(prior));report.priorMatches=finger(old[0])===finger(find(prev,key)[0])
 report.contacts=fs.readFileSync('../../../master-round-6/assets/contacts.csv','utf8').trim().split('\n').length-1
 console.log(report)
 if(process.argv.includes('--probe'))return
 let expected=new Map(scene(doc).listChildren().map(n=>[n.getName(),finger(n)]))
 old[0].dispose()
 const raw=fs.readFileSync('model.glb'),src=await io.readBinary(raw),n=scene(src).listChildren()[0]
 assert.equal(scene(src).listChildren().length,1);assert.equal(n.getName(),key);assert.deepEqual(n.getMatrix(),id)
 const issues=await dep('gltf-validator').validateBytes(raw,{maxIssues:1000})
 fs.writeFileSync('validator.json',JSON.stringify(issues,null,2));assert.equal(issues.issues.numErrors+issues.issues.numWarnings,0)
 Object.assign(report,{sha:sha(raw),bytes:raw.length,materials:src.getRoot().listMaterials().length,textures:src.getRoot().listTextures().map(i=>i.getSize()),triangles:issues.info.totalTriangleCount})
 expected.set(key,finger(n))
 const map=mergeDocuments(doc,src);map.get(scene(src)).dispose();scene(doc).addChild(map.get(n))
 await doc.transform(prune(),unpartition())
 const out=await io.writeBinary(doc),re=await io.readBinary(out)
 assert.equal(scene(re).listChildren().length,expected.size)
 for(const [k,h] of expected){const ns=find(re,k);assert.equal(ns.length,1);assert.equal(finger(ns[0]),h,k)}
 assert(!find(re,'RUL_BRIDGE').length)
 const result=await dep('gltf-validator').validateBytes(out)
 Object.assign(report,{otherRoots:expected.size-1,combinedErrors:result.issues.numErrors,combinedWarnings:result.issues.numWarnings})
 fs.writeFileSync('.work/test.glb',out);fs.writeFileSync('integration.json',JSON.stringify(report,null,2));console.log(report)
})().catch(e=>{console.error(e.stack.slice(0,520));process.exitCode=1})
