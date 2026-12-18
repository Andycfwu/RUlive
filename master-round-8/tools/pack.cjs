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
   for(const t of [m?.getBaseColorTexture(),m?.getNormalTexture(),m?.getMetallicRoughnessTexture()])if(t)h.update(t.getImage())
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
const {Kit,atlas}=require('./kit.cjs')
const folder='master-round-8/assets/',tree='canopy estimate',data=JSON.parse(fs.readFileSync(folder+'scene.json'))
const base='master-round-7-apartments/assets/'
const specs=JSON.parse(fs.readFileSync(base+'assembly.json'))
function pattern(kind){
 const svg=['<svg width="512" height="512" xmlns="http://www.w3.org/2000/svg">']
 const rect=(x,y,w,h,c)=>svg.push('<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" fill="#'+c+'"/>')
 if(kind==='earth'){
  rect(0,0,512,512,'634931')
  for(let j=0;j<6754;j++)rect((j*131)%512,(j*217+Math.floor(j/512)*121)%512,2+j%5,1+j%3,['73553c','59412a','493326'][j%3])
 }else{
  rect(0,0,512,512,'877464')
  for(let j=0;j<8;j++)for(let i=0;i<8;i++)for(let k=0;k<2;k++){
   const c=['b89078','be9276','af8169','bc977d','b88b70'][(i*177+j*41+k*73+i*j*11)%5]
   if((i+j)%2)rect(i*64+1,j*64+k*32+1,62,30,c)
   else rect(i*64+k*32+1,j*64+1,30,62,c)
  }
 }
 svg.push('</svg>')
 return requireLib('sharp')(Buffer.from(svg.join(''))).png().toBuffer()
}
function collision(a){
 const [x,y]=a.xy,o=[x-235,a.H-35,849-y]
 const rot=a.yaw*Math.PI/180,c=Math.cos(rot),s=Math.sin(rot)
 const move=(u,v)=>[o[0]+u*c+v*s,o[2]+v*c-u*s]
 const line=(u,v,U,V,r,h=1)=>[...move(u,v),...move(U,V),r,o[1],o[1]+h]
 if(a.type==='multi-stem tree')return [line(0,0,0,0,.24,2)]
 if(a.type===tree)return [line(0,0,0,0,a.dimensions[0]*.031,2)]
 if(a.rack)return [line(-2.34,0,2.34,0,.17)]
 if(a.segments)return a.segments.map(([x,z,w,d])=>{const u=Math.max(0,w-d)/2,v=Math.max(0,d-w)/2;return line(x-u,z-v,x+u,z+v,Math.min(w,d)/2,.48)})
 if(a.type==='bench')return [line(-.76,0,.76,0,.285)]
 if(a.type==='curved seat wall'){
  const p=a.edges.map(([u,v])=>u.map((x,i)=>(x+v[i])/2))
  return p.slice(1).map(([x,h,z],i)=>[p[i][0],p[i][2],x,z,.22,h,h+.64])
 }
 if(a.posts)return a.posts.map(([u,h])=>[...move(u,0),...move(u,0),.35,h-35,h-31])
 return a.rim?[line(0,0,0,0,a.type==='banner lantern'?.18:a.dimensions[0]*.5)]:[]
}
async function run(){
 const source=fs.readFileSync(base+'Livingston.glb')
 assert.equal(sha(source),specs.sha256)
 const doc=await io.readBinary(source),root=doc.getRoot(),scene=root.listScenes()[0],buffer=root.listBuffers()[0]
 const revised=scene.listChildren().find(n=>n.getName()==='Site7 / beck Furnishings')
 const sourceFingerprint=fingerprint(revised)
 const moves=data.items.filter(a=>a.moveFrom)
 for(const a of moves){
  const [x,y,z]=a.moveFrom
  let changed=0
  for(const pr of revised.getMesh().listPrimitives()){
   const pos=pr.getAttribute('POSITION').getArray()
   for(let j=0;j<pos.length;j+=3){
    const distance=Math.hypot(pos[j]+235-x,849-pos[j+2]-y)
    if(distance>.65)continue
    assert(distance<.43)
    pos[j]+=a.xy[0]-x;pos[j+1]+=a.H-z;pos[j+2]-=a.xy[1]-y
    changed++
   }
  }
  assert(changed>30)
 }
 revised.setExtras({...revised.getExtras(),relocated:moves.map(a=>a.id)})
 const proof=scene.listChildren().map(n=>[n.getName(),fingerprint(n)])
 const mats={}
 for(const k of ['solid','atlas','brick','earth']){
  const mat=doc.createMaterial('Livingston '+k).setDoubleSided(true).setMetallicFactor(.035).setRoughnessFactor(.84)
  if(k!=='solid')mat.setBaseColorTexture(doc.createTexture('LIV '+k).setMimeType('image/png').setImage(k==='atlas'?await atlas():await pattern(k)))
  mats[k]=mat
 }
 const attr=(t,arr)=>doc.createAccessor().setType(t).setArray(Float32Array.from(arr)).setBuffer(buffer)
 function model(name,kit){
  const mesh=doc.createMesh(name)
  for(const [k,g] of Object.entries(kit.groups)){
   assert(g.p.length&&g.p.every(Number.isFinite)&&g.uv.every(Number.isFinite))
   const pr=doc.createPrimitive().setMaterial(mats[k])
   for(const [n,a] of Object.entries({POSITION:g.p,NORMAL:g.n,COLOR_0:g.rgb}))pr.setAttribute(n,attr('VEC3',a))
   if(g.uv.length)pr.setAttribute('TEXCOORD_0',attr('VEC2',g.uv))
   mesh.addPrimitive(pr)
  }
  return mesh
 }
 const crowns=[0,1,2].map(i=>{const kit=new Kit();kit.crown(i);return model('Broadleaf '+i,kit)})
 const groups=new Map(),placements=[]
 for(const a of data.items){
  if(a.moveFrom)continue
  const [x,y]=a.xy,planting=a.type===tree||a.type==='multi-stem tree'||!!a.bed
  const key='Outdoors / '+Math.floor(x/96)+' '+Math.floor(y/96)+(planting?' Planting':a.parts?' Finishes':' Fixtures')
  let group=groups.get(key)
  if(!group){
   group=doc.createNode(key).setExtras({outdoorTile:true})
   groups.set(key,group);scene.addChild(group)
  }
  if(!placements.length)group.setExtras({outdoorTile:true,outdoorViews:data.views,floors:data.surfaces})
  const d=a.dimensions,variant=a.type===tree?(d[2]>16?1:d[2]>9?0:2):null
  const node=doc.createNode(a.id).setExtras({outdoorId:a.id,variant,obstacles:collision(a),surface:!!a.parts,kind:a.type})
  if(variant!==null)node.setMesh(crowns[variant]).setScale([d[0]/2,d[2],d[0]/2])
  else{
   const kit=new Kit().build(a)
   // Turf is authored in world coordinates and the tuft geometry in its planting frame.
   if(a.bed){
    const pos=kit.groups.earth.p,c=Math.cos(a.yaw*Math.PI/180),s=Math.sin(a.yaw*Math.PI/180)
    for(let i=0;i<pos.length;i+=3){
     const X=pos[i]-x+235,Z=pos[i+2]-849+y
     pos[i]=c*X-s*Z;pos[i+1]-=a.H-35;pos[i+2]=s*X+c*Z
     const n=kit.groups.earth.n,N=n[i],M=n[i+2]
     n[i]=c*N-s*M;n[i+2]=s*N+c*M
    }
   }
   node.setMesh(model(a.id,kit))
  }
  if((!a.parts||a.bed)&&!a.edges)node.setTranslation([x-235,a.H-35,849-y]).setRotation([0,Math.sin(a.yaw*Math.PI/360),0,Math.cos(a.yaw*Math.PI/360)])
  group.addChild(node);placements.push(a.id)
 }
 const b=await io.writeBinary(doc)
 const info=await check(b)
 const after=await io.readBinary(b),now=after.getRoot().listScenes()[0].listChildren()
 assert.deepEqual(now.slice(0,proof.length).map(n=>[n.getName(),fingerprint(n)]),proof)
 const saved=now.slice(proof.length).flatMap(g=>g.listChildren().map(n=>n.getExtras().outdoorId))
 assert.deepEqual(saved.sort(),placements.sort())
 const log={base:specs.sha256,preserved:proof.length-1,revised:revised.getName(),sourceFingerprint,moves:moves.map(a=>a.id),tiles:groups.size,features:saved.length,...info}
 console.log(JSON.stringify(log).slice(0,600))
 fs.writeFileSync(folder+'assembly.json',JSON.stringify(log,null,2))
 fs.writeFileSync(folder+'Livingston.glb.tmp',b)
 fs.renameSync(folder+'Livingston.glb.tmp',folder+'Livingston.glb')
}
run().catch(e=>{console.error(e);process.exitCode=1})
