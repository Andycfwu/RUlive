const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path')
process.chdir(path.join(__dirname,'..'))
const dep=name=>require(path.resolve('../master-round-5/node_modules',name))
const {NodeIO,PropertyType,getBounds}=dep('@gltf-transform/core'),{mergeDocuments,prune,unpartition,dedup}=dep('@gltf-transform/functions')
const io=new NodeIO().registerExtensions(dep('@gltf-transform/extensions').ALL_EXTENSIONS)
const sha=b=>require('node:crypto').createHash('sha256').update(b).digest('hex')
const read=fs.readFileSync
;(async()=>{
 const raw=read('../master-round-5/assets/RuLive-Master.glb')
 assert.equal(sha(raw),'7d65ac3a8071b264e6275d6ec19f15f9a8d9d8ead3442aae6e1536f659527061')
 const doc=await io.readBinary(raw),root=doc.getRoot(),scene=root.listScenes()[0],log={base:sha(raw),models:{}}
 const keep=['A','B','C','LSC']
 const at=(sc,key)=>sc.listChildren().find(n=>n.getName()===key)
 for(const k of keep)log.models['RUL_'+k]={bounds:getBounds(at(scene,'RUL_'+k))}
 for(const [slug,key] of Object.entries({'dining-commons':'DIN','beck-hall':'BECK','business-school':'RBS','tillett-hall':'TILLETT'})){
  const file='../modeling/'+slug+'/round-2/model.glb',bytes=read(file),src=await io.readBinary(bytes),s=src.getRoot().listScenes()[0]
  const n=s.listChildren()[0],id='RUL_'+key
  assert.equal(s.listChildren().length,1);assert.equal(n.getName(),id);assert(!at(scene,id))
  assert.deepEqual(n.getMatrix(),[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1])
  log.models[id]={file,hash:sha(bytes),bounds:getBounds(n)}
  const map=mergeDocuments(doc,src);map.get(s).dispose();scene.addChild(map.get(n))
 }
 const parts=JSON.parse(read('build/parts.json'))
 const acc=(type,array)=>doc.createAccessor().setType(type).setArray(array).setBuffer(root.listBuffers()[0])
 for (const [name,item] of Object.entries(parts)){
  let node=at(scene,name)
  if(!node){node=doc.createNode(name).setExtras({layer:'Terrain'});scene.addChild(node)}
  const mat=root.listMaterials().find(m=>m.getName()===item.material);assert(mat,item.material)
  const pr=doc.createPrimitive().setMaterial(mat)
  for (const k of ['POSITION','NORMAL','TEXCOORD_0'])if(item[k])pr.setAttribute(k,acc(k==='TEXCOORD_0'?'VEC2':'VEC3',new Float32Array(Uint8Array.from(read('build/'+item[k])).buffer)))
  const indices=new Uint32Array(Uint8Array.from(read('build/'+item.indices)).buffer)
  pr.setIndices(acc('SCALAR',pr.getAttribute('POSITION').getCount()<65536?new Uint16Array(indices):indices))
  node.setMesh(doc.createMesh(name).addPrimitive(pr))
 }
 at(scene,'Terrain / South cut').dispose()
 await doc.transform(prune(),dedup({propertyTypes:[PropertyType.TEXTURE,PropertyType.ACCESSOR]}),unpartition())
 const bytes=await io.writeBinary(doc)
 const result=await dep('gltf-validator').validateBytes(bytes)
 log.sha256=sha(bytes);log.bytes=bytes.length;log.triangles=result.info.totalTriangleCount;log.issues=result.issues
 console.log(bytes.length,log.triangles,result.issues.numErrors,result.issues.numWarnings,result.issues.messages.slice(0,2))
 const reopened=(await io.readBinary(bytes)).getRoot().listScenes()[0]
 for(const [key,item] of Object.entries(log.models)){
  assert.equal(reopened.listChildren().filter(n=>n.getName()===key).length,1)
  assert.deepEqual(getBounds(at(reopened,key)),item.bounds)
 }
 fs.writeFileSync('assets/assembly.json',JSON.stringify(log,null,2))
 assert.equal(result.issues.numErrors+result.issues.numWarnings,0)
 fs.writeFileSync('assets/Livingston-fit.glb',bytes)
})().catch(e=>{console.error(e.message.slice(0,400));process.exitCode=1})
