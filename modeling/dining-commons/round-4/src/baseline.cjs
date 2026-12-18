const deps='../../../../master-round-5/node_modules/',{NodeIO}=require(deps+'@gltf-transform/core'),{ALL_EXTENSIONS}=require(deps+'@gltf-transform/extensions')
const fs=require('fs'),assert=require('assert/strict'),master='../../../master-round-6/assets/'
const hash=b=>require('crypto').createHash('sha256').update(b).digest('hex')
;(async()=>{
 const io=new NodeIO().registerExtensions(ALL_EXTENSIONS),manifest=JSON.parse(fs.readFileSync(master+'assembly.json'))
 assert.equal(hash(fs.readFileSync(master+'Livingston.glb')),manifest.sha256)
 const doc=await io.read(master+'Livingston.glb')
 function sig(d,name){
  const roots=d.getRoot().listScenes()[0].listChildren().filter(x=>x.getName()==name)
  assert.equal(roots.length,1)
  const result=[]
  roots[0].traverse(n=>{
   assert.deepEqual(n.getWorldMatrix(),[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1])
   for(let p of n.getMesh()?.listPrimitives()||[]){
    const a=p.listSemantics().sort().map(k=>[k,hash(p.getAttribute(k).getArray())])
    result.push(JSON.stringify([p.getMaterial().getName(),a,hash(new Uint32Array(p.getIndices().getArray()))]))
   }
  })
  return result.sort()
 }
 for(let [name,path] of [['RUL_LSC','../../student-center/round-5/model.glb'],['RUL_DIN','../../dining-commons/round-3/model.glb']]){
  let h=hash(fs.readFileSync(path));if(manifest.files[name])assert.equal(h,manifest.files[name].sha256)
  const a=sig(doc,name),b=sig(await io.read(path),name)
  console.log(name,h,a.length,b.length,'identical attributed and indexed primitives',a.filter(x=>b.includes(x)).length)
  assert.deepEqual(a,b)
 }
})()
