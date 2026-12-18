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
   for(const a of [...p.listAttributes(),p.getIndices()])if(a)h.update(a.getArray())
  }
 })
 return h.digest('hex')
}
;(async()=>{
 const [r4,r6]=await Promise.all(['../round-4/model.glb','.work/master.glb'].map(p=>io.read(p)))
 function signatures(doc){
  const result={},root=find(doc,'RUL_B')[0]
  root.traverse(n=>{
    const m=n.getMesh(),prims={}
    if(m)for(let p of m.listPrimitives()){
      const k=p.getMaterial(),maps={}
      for(const [i,a] of p.listSemantics().entries())maps[a]=sha(p.listAttributes()[i].getArray())
      maps.INDEX=sha(p.getIndices().getArray())
      prims[k.getName()]={maps,order:p.listSemantics(),pbr:[k.getBaseColorFactor(),k.getMetallicFactor(),k.getRoughnessFactor(),k.getAlphaMode(),k.getDoubleSided()]}
    }
    result[n.getName()]={prims,x:n.getMatrix(),extras:n.getExtras()}
  })
  return result
 }
 let a=signatures(r4),b=signatures(r6)
 const diff=[]
 for(const [n,m] of Object.entries(a)){
   for(let k of ['x','extras'])if(JSON.stringify(m[k])!==JSON.stringify(b[n][k]))diff.push([n,k])
   for(let [k,v] of Object.entries(m.prims))for(let field of ['order','pbr','maps']){
    const d=b[n].prims[k][field]
    if(JSON.stringify(d)!==JSON.stringify(v[field]))diff.push([n,k,field,field==='maps'?Object.keys(d).filter(x=>d[x]!==v[field][x]):d])
   }
 }
 console.log(diff.length,diff.slice(0,4),b.RUL_B.extras)
 fs.writeFileSync('master-delta.json',JSON.stringify(diff,null,2))
})()
