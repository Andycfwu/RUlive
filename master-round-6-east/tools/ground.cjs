const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
process.chdir(path.resolve(__dirname,'..'))
const dep=k=>require(path.resolve('../master-round-5/node_modules',k))
const sha=b=>require('node:crypto').createHash('sha256').update(b).digest('hex')
;(async()=>{
 const io=new (dep('@gltf-transform/core').NodeIO)().registerExtensions(dep('@gltf-transform/extensions').ALL_EXTENSIONS)
 const bytes=fs.readFileSync('assets/Livingston-fit.glb')
 const doc=await io.readBinary(bytes),scene=doc.getRoot().listScenes()[0]
 for(const n of scene.listChildren())if(!n.getName().startsWith('Terrain / Fit '))n.dispose()
 const layers=scene.listChildren().map(n=>n.getName())
 assert.equal(layers.length,6)
 await doc.transform(dep('@gltf-transform/functions').prune())
 const ground=await io.writeBinary(doc),result=await dep('gltf-validator').validateBytes(ground)
 assert.equal(result.issues.numWarnings+result.issues.numErrors,0)
 const again=(await io.readBinary(ground)).getRoot().listScenes()[0]
 for(const n of again.listChildren()){
  const pr=n.getMesh().listPrimitives()[0],src=scene.listChildren().find(o=>o.getName()===n.getName()).getMesh().listPrimitives()[0]
  assert.deepEqual(pr.getAttribute('POSITION').getArray(),src.getAttribute('POSITION').getArray())
  assert.deepEqual(pr.getIndices().getArray(),src.getIndices().getArray())
 }
 fs.writeFileSync('assets/Ground.glb',ground)
 fs.writeFileSync('assets/ground.json',JSON.stringify({source:sha(bytes),layers,bytes:ground.length,sha256:sha(ground),issues:result.issues},null,2))
})().catch(e=>{console.error(e);process.exitCode=1})
