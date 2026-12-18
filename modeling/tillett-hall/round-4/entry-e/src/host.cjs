const fs=require('fs'),path=require('path'),assert=require('node:assert/strict')
const io=new (require(path.resolve('../../../../master-round-5/node_modules/@gltf-transform/core')).NodeIO)().registerExtensions(require(path.resolve('../../../../master-round-5/node_modules/@gltf-transform/extensions')).ALL_EXTENSIONS)
const sha=b=>require('crypto').createHash('sha256').update(b).digest('hex')
function fingerprint(n){
 const h=require('crypto').createHash('sha256')
 n.traverse(o=>{
  h.update(JSON.stringify([o.getName(),o.getMatrix()]))
  for(const p of o.getMesh()?.listPrimitives()||[]){
   const m=p.getMaterial()
   h.update(JSON.stringify([m.getName(),m.getBaseColorFactor(),m.getRoughnessFactor(),m.getMetallicFactor(),m.getAlphaMode()]))
   for(const t of [m.getBaseColorTexture(),m.getNormalTexture(),m.getMetallicRoughnessTexture()])if(t)h.update(t.getImage())
   for(const a of [...p.listAttributes(),p.getIndices()])if(a)h.update(a.getArray())
  }
 })
 return h.digest('hex')
}
;(async()=>{
 const name=process.argv[2],dir='../../../../master-round-7-combined/assets/',assembly=JSON.parse(fs.readFileSync(dir+'assembly.json'))
 const out={}
 for (const [key,file] of Object.entries({host:dir+'Livingston.glb',prior:'../model.glb',revision:'model.glb'})){
  const bytes=fs.readFileSync(file),doc=await io.readBinary(bytes)
  const roots=doc.getRoot().listScenes()[0].listChildren()
  const targets=roots.filter(n=>n.getName()===name)
  assert.equal(targets.length,1)
  if(key!=='host')assert.equal(roots.length,1)
  const root=targets[0];assert.deepEqual(root.getMatrix(),[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1])
  out[key]={file,sha256:sha(bytes),root:name,fingerprint:fingerprint(root),meshes:doc.getRoot().listMeshes().length}
 }
 assert.equal(out.host.sha256,assembly.sha256)
 assert.equal(out.host.sha256,'c5e4035f13b7fd52424d1da0c06db5b8cdc53d376063ae84658164af27135653')
 fs.writeFileSync('host.json',JSON.stringify(out,null,2))
 assert.equal(out.host.fingerprint,out.prior.fingerprint)
})().catch(e=>{console.error(e);process.exitCode=1})
