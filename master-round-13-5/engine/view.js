// Adapted from the integrated master-round-9 view and Livingston prepare path.
import {sha256} from '../../master-round-12-5/vendor/node_modules/js-sha256'
import delivery from './delivery.json'
import * as T from 'three'
import {MeshBVH,acceleratedRaycast} from '../../master-round-12-5/vendor/node_modules/three-mesh-bvh/src/index.js'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {campusLight,batchFacades} from '../../master-round-5/review/campus.js'
import {terrainFinish} from '../../campus-map/lighting.js'
import {outdoors} from '../../campus-map/outdoors.js'
const $=id=>document.getElementById(id),canvas=$('scene'),q=new URLSearchParams(location.search),V=(...a)=>new T.Vector3(...a)
const scene=new T.Scene(),cam=new T.PerspectiveCamera(44,1,.13,3200),control=new OrbitControls(cam,canvas)
const renderer=new T.WebGLRenderer({canvas,antialias:true,powerPreference:'high-performance'}),loader=new GLTFLoader(),ray=new T.Raycaster()
const light=new T.DirectionalLight(0xfff3df,2),sky=new T.HemisphereLight(0xe0efff,0xffefda,1.7)
scene.background=new T.Color(0xdce9f1);scene.add(light,light.target,sky)
renderer.setPixelRatio(Math.min(devicePixelRatio,1.5))
control.maxPolarAngle=Math.PI*.496;control.maxDistance=1920;control.minDistance=2
const now=()=>performance.now(),num=n=>Math.round(n*100)/100
import volumes from './volumes.json'
import localBounds from './context-bounds.json'
import landmarks from './landmarks.json'
const {hash,touchOnly}=window.RUL,previews=new Map()
let catalog,names
const live=new Map(),pending=new Map(),groups=new Map(),failed=new Map(),keys=new Set()
let manifest,meta,campus,selected,shot,mode='orbit',unloaded=true,yaw=0,pitch=0,drag,first,readyAt,start,epoch=0
let raf=0,last=0,statsAt=0,scheduled=0,active=0,samples=[],queue=[],desired=new Map(),aborted=0,discarded=0,evicted=0,log=[],bridge=true,starting=false,previousFocus
import {pilot} from './pilot.js'
const bsc=pilot(scene,renderer,light,sky,cam,live)
import {syncLayers} from './layers.js'
import {presets,isHigh,centerUI} from './centers.js'
let prior=q.get('baseline')==='1',study=q.get('study')==='1',siteBodies=[],category=1
const comparison=()=>selected==='4160'?!study:prior
function choicesFor(id){
 const rows=groups.get(id)
 if((id==='building:4160'&&study)||(id==='site:621_750:r8-walk'&&selected==='4160'))return [...rows.slice(0,-1),manifest.comparison.find(a=>a.id===id)]
 if(!prior||id!==idOf())return rows
 if(id==='building:3834')return manifest.comparison.filter(a=>a.id===id)
 return rows.at(-1).qa?rows.slice(0,-1):rows
}
const finish=a=>a.id.endsWith(':finish')&&a.source==='KIT'
const ground=a=>a.role==='walk'||a.kind==='terrain'||finish(a)
const staged=new Map()
function pair(a){
 if(a.kind==='terrain')return 'site:'+a.home+':finish'
 if(finish(a))return 'terrain:'+a.cells[0]
}
function commit(obj){
 const old=live.get(obj.row.id)
 if(old)free(old)
 live.set(obj.row.id,obj)
 if(obj.root)scene.add(obj.root)
 siteBodies=syncLayers(live)
}
// Keep both old layers visible until both replacements decode successfully.
function commitTogether(obj){
 const a=obj.row,k=pair(a),other=desired.get(k)
 if(!other||other.lod!==a.lod||live.get(k)?.row.lod===a.lod){commit(obj);return}
 if(staged.has(k)){
  const mate=staged.get(k);staged.delete(k);commit(mate);commit(obj)
 }else if(failed.has(k)){
  if(!live.has(a.id)&&a.kind==='terrain')commit(obj)
  else free(obj)
 }else staged.set(a.id,obj)
}
const roundCell=(x,z)=>Math.floor((155235+x)/250)+'_'+Math.floor((187849-z)/250)
const idOf=()=> 'building:'+selected
const near=(b,e,n)=>Math.hypot(Math.max(0,b[0]-e,e-b[2]),Math.max(0,b[1]-n,n-b[3]))
const focus=()=>mode==='eye'?cam.position:control.target
const digest=async b=>!globalThis.crypto?.subtle?sha256(b):Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),v=>v.toString(16).padStart(2,'0')).join('')
function free(obj){
 if(!obj?.root)return
 obj.root.removeFromParent();obj.reflection?.dispose()
 const freeSet=new Set(obj.geometries||[])
 obj.root.traverse(o=>{
  if(o.isInstancedMesh)o.dispose()
  if(o.geometry)freeSet.add(o.geometry)
  for(const m of [].concat(o.material||[])){
   freeSet.add(m);for(const tx of Object.values(m))if(tx?.isTexture&&!tx.isRenderTargetTexture)freeSet.add(tx)
  }
 })
 for(const a of freeSet){if(a.isTexture)a.image?.close?.();a.dispose()}
}
function prepare(root,row){
 const geometries=new Set(),v={root,row,geometries,floors:[]}
 root.userData.runId=row.id
 if(row.role==='detail'&&!row.qa){
  batchFacades(root)
  campusLight(root)(true)
  // Take ownership of the filtered environment and release convolution scratch
  // immediately. Three's lazy renderer cache otherwise lives until renderer teardown.
  root.traverse(o=>{
   const m=o.material
   if(!m?.envMap||m.envMap.mapping!==T.EquirectangularReflectionMapping)return
   if(!v.reflection){
    const filter=new T.PMREMGenerator(renderer),source=m.envMap
    v.reflection=filter.fromEquirectangular(source)
    filter.dispose();source.dispose()
   }
   m.envMap=v.reflection.texture
  })
 }
 if(row.source==='R8')terrainFinish(root)
 if(row.role==='facade')root.traverse(o=>{if(o.isMesh)o.material.flatShading=true})
 if(row.role==='outdoor'){
  const tile=root.children[0]
  tile.userData.outdoorViews??={};tile.userData.floors??=[]
  root.traverse(o=>{if(o.geometry)geometries.add(o.geometry)})
  v.env=outdoors(root,{},[])
 }
 root.traverse(o=>{
  if(!o.isMesh)return
  for(const m of [].concat(o.material)){
   if(m.map)m.map.anisotropy=4
   if(m.transmission)m.transmission=0
   if(m.name==='Paint')Object.assign(m,{polygonOffset:true,polygonOffsetFactor:-1,polygonOffsetUnits:-2})
  }
  bsc.prepare(o,manifest.comparison.includes(row)?{...row,previous:true}:row,v)
  // Accelerate only static triangle tests. Indirect traversal preserves index order.
  if(row.source==='BSC'&&o.raycast===T.Mesh.prototype.raycast&&!o.isInstancedMesh&&!o.isSkinnedMesh&&o.geometry.attributes.position.count>=300){
   o.geometry.boundsTree??=new MeshBVH(o.geometry,{indirect:true,maxLeafTris:16})
   o.raycast=acceleratedRaycast
  }
  if(ground(row)||row.qa?.floors?.includes(o.userData.name||o.name))v.floors.push(o)
  if(row.role==='walk'&&!row.lod){
   const m=o.material
   if(/Brick|Border/.test(m.name))m.color.setHex(0xb17e6a)
   else if(/Concrete|Piazza|Walk|Pavers|Plaza_Plaza|Band|Coping/.test(m.name))m.color.setHex(0xc6bfb0)
   else if(/Mulch|Soil/.test(m.name))m.color.setHex(0x74573e)
  }
  o.onBeforeRender=()=>{v.drawn=true}
 })
 root.updateMatrixWorld(true)
 v.box=new T.Box3().setFromObject(root)
 if(['walk','context','landscape','terrain','site'].includes(row.role)){
  v.cull=[]
  root.traverse(o=>{
   if(o.isMesh&&!o.isInstancedMesh){o.geometry.computeBoundingBox();v.cull.push([o,o.geometry.boundingBox.clone().applyMatrix4(o.matrixWorld)])}
  })
 }
 return v
}
// The same body slice as campus-map/outdoors.js. Index released triangles once,
// independently of visual replacements. Local bins are 6 metres wide.
function collision(buf,row){
 const a=new Float32Array(buf),bins=new Map()
 for(let i=0;i<a.length;i+=9){
  let x=Math.min(a[i],a[i+3],a[i+6])-.23,X=Math.max(a[i],a[i+3],a[i+6])+.23
  let z=Math.min(a[i+2],a[i+5],a[i+8])-.23,Z=Math.max(a[i+2],a[i+5],a[i+8])+.23
  for(let u=Math.floor(x/6);u<=Math.floor(X/6);u++)for(let w=Math.floor(z/6);w<=Math.floor(Z/6);w++){
   const k=u*10000+w;if(!bins.has(k))bins.set(k,[]);bins.get(k).push(i)
  }
 }
 return {a,bins,row}
}
function segment(px,pz,x,z,X,Z,w){
 const dx=X-x,dz=Z-z,t=T.MathUtils.clamp(((px-x)*dx+(pz-z)*dz)/(dx*dx+dz*dz||1),0,1)
 return (px-x-dx*t)**2+(pz-z-dz*t)**2<w*w
}
function hit(x,z,h){
 for(const o of [...meta.kitObstacles,...siteBodies]){
  if(h+.18>=o.top||h+1.72<=o.base||near(o.bounds,x+155235,187849-z)>.23)continue
  let inside=false
  for(let i=1;i<o.ring.length;i++){
   const [u,v]=o.ring[i-1],[U,V]=o.ring[i]
   if(segment(x,z,u,v,U,V,.225))return 'KIT'
   if((v>z)!==(V>z)&&x<(U-u)*(z-v)/(V-v)+u)inside=!inside
  }
  if(inside)return 'KIT'
 }
 for(const [u,v,U,V,r,y,Y] of meta.obstacles)if(h+.18<Y&&h+1.72>y&&segment(x,z,u,v,U,V,r+.224))return 'site'
 const bin=Math.floor(x/6)*10000+Math.floor(z/6)
 for(const a of guards){
  if(near(a.bounds,x+155235,187849-z)>.24)continue
  const c=live.get(a.id);if(!c)return 'collision pending'
  const t=c.a
  for(const i of c.bins.get(bin)||[]){
   const lo=Math.max(h+.265,Math.min(t[i+1],t[i+4],t[i+7])),hi=Math.min(h+1.72,Math.max(t[i+1],t[i+4],t[i+7]))
   if(lo>hi)continue
   const y=(lo+hi)*.5
   let u,v
   for(let j=i;j<i+9;j+=3){
    const k=j===i+6?i:j+3
    if((t[j+1]>y)===(t[k+1]>y))continue
    const s=(y-t[j+1])/(t[k+1]-t[j+1]),U=t[j]+s*(t[k]-t[j]),V=t[j+2]+s*(t[k+2]-t[j+2])
    if(u!==undefined&&segment(x,z,u,v,U,V,.21))return 'legacy'
    u=U;v=V
   }
  }
 }
 for(const a of desired.values()){
  if(a.qa?.requires||finish(a)||a.kind!=='building'&&a.source!=='KIT'||near(a.bounds,x+155235,187849-z)>.3)continue
  const v=live.get(a.id);if(!v)return 'model pending'
  if(a.source==='R8'&&a.role!=='bridge'||manifest.protected[a.id.slice(9)]&&v.row.lod===2)continue
  for(const dy of [.28,.94,1.63]){
   for(const d of [V(1,0,0),V(0,0,1)]){
    ray.set(V(x,h+dy,z).addScaledVector(d,-.25),d);ray.far=.5
    if(ray.intersectObject(v.root,true).length){ray.far=Infinity;return 'model'}
   }
  }
 }
 ray.far=Infinity;return null
}
const guards=[],clip=new T.Frustum(),vp=new T.Matrix4()
function floor(x,z,withLayer=false){
 let high=-Infinity,name='',deck
 const probe=(mesh,x,z)=>{
  ray.set(V(x,500,z),V(0,-1,0));ray.far=Infinity
  return ray.intersectObject(mesh,false)[0]?.point.y
 }
 for(const {floors,row} of live.values()){
  if(row.qa?.requires&&!live.get(row.id).root.visible)continue
  if(row.source==='BSC'||!floors?.length||near(row.bounds,155235+x,187849-z)>.03)continue
  for(const m of floors){
   const label=m.userData.name||m.parent.userData.name||m.name
   if(label.includes('Garden deck'))deck=m
   const y=probe(m,x,z)
   if(y>high){high=y;name=label}
  }
 }
 if(deck&&x>124&&x<133&&z>17&&z<51)for(const dx of [-.024,.024]){
  const y=probe(deck,x,z+dx);if(y>high){high=y;name='Bridge / Garden deck'}
 }
 const obj=live.get('building:3834')
 if(obj?.row.source==='BSC')for(const m of obj.floors){
  const y=probe(m,x,z)
  if(y!==undefined){high=y;name='Busch plaza'}
 }
 if(!isFinite(high))return null
 return withLayer?{H:high+35,name}:high
}
function drop(id){
 if(id==="building:3834")compareBuffers.clear()
 const v=live.get(id);if(v){free(v);live.delete(id);evicted++}
}
function cancel(id){
 const r=pending.get(id);if(r){r.controller.abort();pending.delete(id);aborted++}
}
const compareBuffers=new Map()
async function fetchOne(row){
 const {id}=row,token={controller:new AbortController(),row},t=now(),generation=epoch
 const source=row
 const variant=(touchOnly||innerWidth<720)&&!q.has('review')&&delivery[row.sha256]
 if(variant)row={...row,...variant}
 const stale=()=>generation!==epoch||pending.get(id)!==token
 pending.set(id,token);active++
 let obj
 try{
  let res,buf=compareBuffers.get(row.sha256)
  if(!buf){
   res=await fetch('/'+row.path,{signal:token.controller.signal})
   if(!res.ok)throw Error('HTTP '+res.status)
   buf=await res.arrayBuffer()
  }
  const got=now()
  if(stale())return
  if(buf.byteLength!==row.bytes||await digest(buf)!==row.sha256)throw Error('integrity')
  if(stale())return
  if(row.source==='BSC'&&!stale())compareBuffers.set(row.sha256,buf)
  const parse=now()
  if(row.kind==='collision')obj=collision(buf,row)
  else{
   const {scene:root}=await loader.parseAsync(buf,'')
   obj={root}
   if(!stale()){obj=prepare(root,source);if(variant)obj.delivery=row.sha256}
  }
  if(stale()){discarded++;free(obj);return}
  // Commit as a single synchronous scene transaction. Retain the old root on failure.
  commitTogether(obj)
  const entry=res&&performance.getEntriesByName(res.url).at(-1)
  log.push({id,lod:row.lod,ms:num(now()-t),fetchMs:num(got-t),parseMs:num(now()-parse),wire:entry?.transferSize,bytes:row.bytes})
  if(log.length>400)log.shift()
 }catch(e){
  if(obj)free(obj)
  if(!stale()){
   failed.set(id,{lod:row.lod,message:e.message})
   const k=pair(row),mate=staged.get(k)
   if(mate){staged.delete(k);commitTogether(mate)}
   if(!live.has(id)&&row.kind==='building'&&row.lod>0)queue.unshift((choicesFor(id))[0])
  }
 }finally{
  if(!stale()){
   pending.delete(id)
   const target=desired.get(id)
   if(source.role==='facade'&&target?.lod===2&&source.sourceHash===target.sha256){
    failed.delete(id);queue.unshift(target)
   }
  }
  active--;pump();draw()
 }
}
function pump(){
 while(active<(touchOnly?4:6)&&queue.length){
  const row=queue.shift()
  if(!pending.has(row.id)&&live.get(row.id)?.row.sha256!==row.sha256)fetchOne(row)
 }
 if(!pending.size&&!queue.length&&!unloaded){
  if(starting&&mode==='eye')seat()
  status()
 }
}
function schedule(){
 if(unloaded||!manifest)return
 clearTimeout(scheduled);scheduled=0
 const f=focus(),e=f.x+155235,n=187849-f.z,ce=cam.position.x+155235,cn=187849-cam.position.z
 previousFocus=f.clone()
 const small=touchOnly||canvas.clientWidth<720
 const browse=mode==='orbit'&&!q.has('review')
 cam.updateMatrixWorld()
 clip.setFromProjectionMatrix(vp.multiplyMatrices(cam.projectionMatrix,cam.matrixWorldInverse))
 const arrival=mode==='orbit'&&selected==='4160'&&!q.has('review')&&cam.position.y>20&&cam.position.y<70
 const range=mode==='eye'?(small?88:154):T.MathUtils.clamp(cam.position.distanceTo(f)*.81,small?105:155,510)
 const ids=new Set(),pool=[]
 for(const [u,v,r] of [[e,n,range+85],[ce,cn,112]]){
  for(let i=Math.floor((u-r)/250);i<=Math.floor((u+r)/250);i++)for(let j=Math.floor((v-r)/250);j<=Math.floor((v+r)/250);j++)
   for(const id of manifest.spatial[i+'_'+j]||[])ids.add(id)
 }
 for(const id of ids){
  const rows=choicesFor(id),low=rows[0],top=rows.at(-1),role=top.role
  const old=live.get(id)?.row,keep=old?30:0
  const volume=volumes[id],bounds=volume||(browse&&localBounds[id])||top.bounds
  const d=near(bounds,e,n),h=near(bounds,ce,cn),y=volume?volume.slice(4):top.y
  const dist=Math.hypot(h,Math.max(0,cam.position.y-(y?.[1]??18), (y?.[0]??-15)-cam.position.y))
  let row=low,priority=d
  const preview=!prior&&!study&&mode!=='plan'&&!q.has('review')&&previews.get(id)
  const visible=clip.intersectsBox(new T.Box3(V(bounds[0]-155235,y?.[0]??-25,187849-bounds[3]),V(bounds[2]-155235,y?.[1]??65,187849-bounds[1])))
  if(browse&&small&&!visible&&!old&&id!==idOf()&&(preview||role==='walk'))continue
  if(browse&&small&&!visible&&id!==idOf()&&h>34&&d>46&&!ground(top))continue
  if(top.qa?.requires){
   const i=id.split(':')[2]
   if((prior&&selected===i)||mode==='plan'||cam.position.y>125)continue
   const at=groups.get('building:'+i).at(-1).bounds
   if(near(at,ce,cn)>(old?99:78)&&dist>(old?78:52))continue
   priority=-180+d
  }else if(top.kind==='collision'){
   if(mode!=='eye'||h>22+keep)continue
   priority=-500
  }else if(role==='bridge'){
   if(!bridge||d>145+keep&&h>90+keep)continue
   if(preview&&(touchOnly||dist>(old?.lod===2?38:14)))row=preview
  }else if(role==='landscape'||role==='context'){
   const bed=id.includes(':bed')
   if(arrival&&role==='landscape'&&h>24&&d>36)continue
   if(small&&mode==='eye'&&dist>36&&!old)continue
   if(small&&browse&&!bed&&(dist>32+Math.min(keep,8)||!visible))continue
   if(dist>(bed?11:role==='landscape'?48:(small?55:82))+(bed?Math.min(keep,5):keep))continue
   priority=300+dist
  }else if(role==='outdoor'){
   if(arrival&&d>(small?57:92)&&h>52)continue
   if(d>(small?115:185)+keep&&h>(small?85:150)+keep)continue
   priority=190+d
  }else if(role==='walk'){
   if(arrival&&d>95&&h>52)continue
   if(small&&browse&&d>68+keep&&h>36&&cam.position.y<60)continue
   if(d>range+keep&&h>40)continue
   if(dist<(old?.lod===2?38:18)&&mode!=='plan'&&!(touchOnly&&browse)&&top.id.split(':')[1]===roundCell(cam.position.x,cam.position.z))row=top
   priority=-260+d
  }else{
   if(d>range+keep+24&&h>55&&id!==idOf()&&!(preview&&visible&&d<(small?175:235)))continue
   if(!preview&&top.kind==='building'&&top.lod===2&&rows.length>1){
    if(arrival&&top.id!==idOf()&&top.source!=='BSC')row=rows.find(a=>a.lod===1)||low
    else if(top.qa&&mode!=='plan'&&dist<(old?.lod===2?99:78))row=top
    else if(top.source==='BSC'&&dist<(old?.lod===2?185:152))row=top
    else if(!top.qa&&top.source!=='BSC'&&dist<(old?.lod===2?69:42)){
     // Keep distant apartments and Dining at LOD1 on student-center arrivals.
     const neighbor=selected==='4160'&&id!==idOf()&&(mode==='eye'||small)
     row=neighbor&&dist>(old?.lod===2?16:10)?rows.find(a=>a.lod===1)||low:top
    }
    else if(dist<(old?.lod===1?145:112))row=rows.find(a=>a.lod===1)||low
   }else if(dist<(old?.lod===1?105:76))row=top
   if(preview&&top.kind==='building'){
    // Give visible destinations their real silhouette and facade before nearby detail.
    const active=id===idOf(),exit=old?.lod===2?14:0
    const upgrade=mode==='eye'?active||dist<14+exit:
     active?dist<(small?19:44)+exit:!small&&visible&&dist<20+exit&&cam.position.y<23
    row=upgrade?top:preview
    if(!active&&(!visible&&d>85||dist>370)&&d>120)row=rows.find(a=>a.lod===1)||low
    if(row===preview)priority=-100+d/2
   }
   if(!preview&&mode!=='plan'&&top.kind==='building'&&top.lod===1&&(visible||d<110))row=top
   // Keep the selected landmark's facade readable when its full extent fits a phone.
   if(volume&&id===idOf()&&browse&&row.lod===0&&dist<Math.max(155,Math.hypot(bounds[2]-bounds[0],bounds[3]-bounds[1])*3.3))row=rows.find(a=>a.lod===1)||low
   if(top.kind==='terrain')priority=-230+d
   if(id===idOf())priority=-350
  }
  pool.push({row,priority,dist,d,low})
 }
 // Cap proactive fringe reads. Already-live objects use a larger exit radius.
 desired=new Map()
 let spare=520000,detail=0
 for(const p of pool.sort((a,b)=>a.priority-b.priority)){
  let {row,low}=p
  if(row.role==='detail'&&row.id!==idOf()&&++detail>1)row=(browse&&previews.get(row.id))||low
  if(row.id!==idOf()&&row.role!=='facade'&&p.d>range&&p.dist>55&&!live.has(row.id)&&!ground(row)){
   if(row.bytes>spare)continue
   spare-=row.bytes
  }
  desired.set(row.id,row)
 }
 for(const [id,a] of desired)if(finish(a)){
  const mate=desired.get(pair(a))
  if(!mate){desired.delete(id);continue}
  const sync=groups.get(id).find(b=>b.lod===mate.lod)
  if(sync)desired.set(id,sync)
 }
 for(const row of [...desired.values()]){
  for(const [k,h] of Object.entries(row.qa?.requires||{})){
   const mate=groups.get(k)?.find(a=>a.sha256===h)
   if(!mate)throw Error('bad support '+k)
   desired.set(k,mate)
  }
 }
 for(const [id,v] of staged)if(desired.get(id)?.sha256!==v.row.sha256||!desired.has(pair(v.row))){free(v);staged.delete(id)}
 for(const [id,r] of pending)if(desired.get(id)?.sha256!==r.row.sha256&&!(mode==='orbit'&&r.row.sourceHash&&r.row.sourceHash===desired.get(id)?.sha256))cancel(id)
 for(const id of live.keys())if(!desired.has(id))drop(id)
 siteBodies=syncLayers(live)
 for(const [id,fail] of failed)if(desired.get(id)?.lod!==fail.lod)failed.delete(id)
 queue=[]
 for(const [id,row] of desired){
  if(staged.has(id)||pending.has(id)||live.get(id)?.row.sha256===row.sha256)continue
  if(!failed.has(id)){
   // Start with a single cheap draw at a cold 3D destination. Swap in place once decoded.
   const first=browse&&id===idOf()&&row.lod===2&&!live.has(id)&&previews.get(id)
   queue.push(first||row)
  }
  else if(!live.has(id)&&groups.get(id)[0]!==row)queue.push(groups.get(id)[0])
 }
 pump();draw()
}
function queueUpdate(){
 if(!unloaded&&!scheduled)scheduled=setTimeout(schedule,115)
}
function clear(){
 compareBuffers.clear()
 epoch++;unloaded=true;starting=false
 clearTimeout(scheduled);scheduled=0
 for(const id of pending.keys())cancel(id)
 for(const id of live.keys())drop(id)
 for(const v of staged.values())free(v);staged.clear();failed.clear();desired.clear();queue=[];samples=[];keys.clear();log=[];drag=null
 first=readyAt=null;control.enabled=false;$('pad').hidden=true
 renderer.renderLists.dispose();renderer.render(scene,cam);status();draw()
}
let aim=V(),walkStart,blocked='',lastDrawn=[],startView
function seat(){
 starting=false
 const p=cam.position,base=startView||p.clone()
 for(let i=0;i<=48;i++){
  const a=i*2.4,r=i===0?0:Math.ceil(i/8)*1.1,x=base.x+Math.cos(a)*r,z=base.z+Math.sin(a)*r
  const h=floor(x,z)
  if(h==null||hit(x,z,h))continue
  p.set(x,h+1.68,z)
  const d=aim.clone().sub(p).normalize()
  yaw=Math.atan2(-d.x,-d.z);pitch=T.MathUtils.clamp(Math.asin(d.y),-.42,.42)
  orient();walkStart=p.toArray();blocked='';return
 }
 blocked='No verified model support at this start. Try a different viewpoint.'
 $('note').textContent=blocked
 mode='orbit';switchView(mode)
}
function orient(){cam.rotation.set(pitch,yaw,0,'YXZ');draw()}
function frame(which,eyeOverride){
 if(touchOnly&&which==='eye'){which='orbit';shot=0;eyeOverride=null}
 mode=['eye','orbit','plan'].includes(which)?which:'orbit'
 keys.clear();drag=null;blocked='';$('note').textContent=''
 const [e,n]=meta.centers[campus],a=names.get(selected),b=a?.bounds||[e,n,e,n]
 const base=V((b[0]+b[2])/2-155235,a?.height??0,187849-(b[1]+b[3])/2)
 const views=meta.places[selected]?.views
 if(presets[selected]){
  if(mode==='eye'&&isHigh(selected,shot))shot=presets[selected][category]
  if(mode==='orbit'&&!isHigh(selected,shot))shot=0
 }
 $('angle').hidden=!views
 if(views){
  if(!views[shot])shot=0
  $('angle').replaceChildren(...views.map(([label],i)=>new Option(label,i)));$('angle').value=shot
 }
 const scale=Math.max(.34,Math.min(1,cam.aspect))
 cam.fov=44;control.enabled=mode!=='eye';control.enableRotate=mode==='orbit'
 control.screenSpacePanning=mode!=='plan';control.mouseButtons.LEFT=mode==='plan'?T.MOUSE.PAN:T.MOUSE.ROTATE
 control.touches.ONE=mode==='plan'?T.TOUCH.PAN:T.TOUCH.ROTATE
 for(const k of ['orbit','plan','eye'])$(k).setAttribute('aria-pressed',k===mode)
 $('pad').hidden=mode!=='eye'
 $('help').textContent=mode==='eye'?'Drag to look · WASD or arrows · Inspection only':mode==='plan'?'North up · Drag to pan · Scroll to zoom':'Drag to orbit · Right drag to pan · Scroll to zoom'
 aim=base.clone()
 const radius=Math.max(52,Math.hypot(b[2]-b[0],b[3]-b[1]))
 if(views&&mode!=='plan'){
  const [,at,to,fov]=views[mode==='eye'?(shot||(selected==='4177'?2:1)):shot]
  cam.position.set(...at);aim.set(...to);cam.fov=fov||45
  if(touchOnly&&mode==='orbit'&&!shot&&selected==='4176'){
   cam.position.set(98,46,208);aim.set(8,4,273);cam.fov=57
  }else if(mode==='orbit'&&!shot)cam.position.sub(aim).multiplyScalar(1/Math.pow(scale,.68)).add(aim)
 }else if(mode==='eye'){
  cam.position.copy(base).add(V(0,2,(b[3]-b[1])/2+10));aim.y+=3
  const path=meta.approaches[campus]?.points
  if(selected===meta.centers[campus][2]&&path?.length){
   const [x,z]=path[0];cam.position.set(x,base.y+2,-z)
   const [u,v]=path.at(-1);aim.set(u,base.y+2,-v)
  }
 }else if(mode==='plan'){
  cam.position.copy(base).add(V(0,canvas.clientWidth<720?350:Math.min(1300,470/scale),.01))
 }else cam.position.copy(base).add(V(-.73,.83,.96).multiplyScalar(radius/Math.sqrt(scale)))
 // Fit only initial touch arrivals. Never recenter a drag, QA camera or Walk.
 const volume=volumes['building:'+selected]
 if(touchOnly&&cam.aspect<1&&mode==='orbit'&&!views&&volume){
  const [x,z,X,Z,lo,hi]=volume
  const back=cam.position.clone().sub(aim).normalize()
  const right=V(0,1,0).cross(back).normalize(),up=back.clone().cross(right)
  const tangent=Math.tan(cam.fov*Math.PI/360)
  aim.set((x+X)/2-155235,(lo+hi)/2,187849-(z+Z)/2)
  let distance=44
  for(const a of [x,X])for(const b of [z,Z])for(const h of [lo,hi]){
   const delta=V(a-155235,h,187849-b).sub(aim)
   distance=Math.max(distance,delta.dot(back)+Math.max(Math.abs(delta.dot(right))/(.86*cam.aspect),Math.abs(delta.dot(up))/.44)/tangent)
  }
  cam.position.copy(aim).addScaledVector(back,distance)
 }
 if(eyeOverride){
  const {E,N,H,heading=0}=eyeOverride
  cam.position.set(E-155235,(H??35)-35+1.68,187849-N)
  aim.copy(cam.position).add(V(Math.sin(heading),0,-Math.cos(heading)).multiplyScalar(10))
 }
 starting=mode==='eye';startView=cam.position.clone()
 if(starting){cam.fov=presets[selected]?(scale<.8?Math.max(80,cam.fov):cam.fov):scale<.8?(selected==='4160'?84:74):63;cam.lookAt(aim)}
 else {control.target.copy(aim);control.update()}
 framing()
 const params=new URLSearchParams({campus,building:selected,view:mode,shot})
 if(prior)params.set('baseline','1')
 if(study)params.set('study','1')
 if(!bridge)params.set('bridge','0')
 history.replaceState(null,'','/?'+params)
}
function switchView(which,point){
 if(unloaded)return
 frame(which,point);schedule()
}
function load(key,id,wanted,view='orbit',angle=0){
 if(!Object.hasOwn(meta.centers,key))throw Error('Unknown campus')
 if(selected&&selected!==String(id||meta.centers[key][2]))prior=false
 if(campus!==key||unloaded)clear()
 else {failed.clear();samples=[];log=[];first=readyAt=null}
 campus=key;selected=String(id||meta.centers[key][2]);shot=Number(angle)||0;unloaded=false
 if(presets[selected]&&presets[selected].includes(shot))category=presets[selected].indexOf(shot)
 $('campus').value=campus
 const choices=catalog.filter(a=>a.campus===key||a.id===selected).map(a=>[a.id,a.name])
 if(key==='livingston')for(const k of ['overview','green','plaza'])choices.unshift([k,meta.places[k].title])
 if(!choices.some(([k])=>k===selected))choices.unshift([selected,'Unknown '+selected])
 $('building').replaceChildren(...choices.map(([k,label])=>new Option(k==='3834'?'Busch Student Center':label+' · '+k,k)))
 $('building').value=selected;$('address').textContent=names.get(selected)?.address||''
 start=now();frame(view)
 if(selected==='4160'&&view==='orbit'&&shot===0&&q.has('arrival')){
   const narrow=innerWidth<760
   cam.position.set(...(narrow?[153,26,128]:[8,47,251]));control.target.set(...(narrow?[114,-9,170]:[86,0,207]));control.update()
 }
 schedule();status()
}
function walk(dt){
 const x=+keys.has('KeyD')-keys.has('KeyA'),z=+keys.has('KeyS')-keys.has('KeyW')
 const s=dt*3/Math.max(1,Math.hypot(x,z)),p=cam.position
 const X=p.x+s*(x*Math.cos(yaw)+z*Math.sin(yaw)),Z=p.z+s*(z*Math.cos(yaw)-x*Math.sin(yaw))
 const y=floor(X,Z)
 blocked=y==null?'Missing surface':Math.abs(y+1.68-p.y)>.245?'Grade break':hit(X,Z,y)||''
 $('note').textContent=blocked
 if(blocked)return
 p.set(X,y+1.68,Z)
 if(previousFocus.distanceTo(p)>5)queueUpdate()
}
function status(){
 if(!manifest)return
 const v=live.get(idOf()),pendingCount=pending.size+queue.length
 $('release').textContent=unloaded?'Reload':'Unload'
 $('path').hidden=campus!=='livingston';$('path').setAttribute('aria-pressed',bridge)
 $('tag').textContent=unloaded?'UNLOADED':(names.get(selected)?.available||meta.places[selected]?'AUTOMATIC DETAIL':'CATALOG ONLY')
 const center=!!presets[selected]&&!unloaded
 $('compare').hidden=$('looks').hidden=!center
 if(center){
  const old=comparison()
  const labels=selected==='3834'?['Revision 2','Blender']:selected==='4160'?['Original','Blender study']:['Round 10.5','Round 11.5']
  $('tag').textContent=(old?'BEFORE':'AFTER')+'  /  '+labels[+!old].toUpperCase()
  $('compare').textContent='Show '+labels[+old]+'   ·   B'
  $('lastShot').textContent=({3834:'Garden',3133:'Passage',6290:'Drive',8320:'Steps',4160:'Plaza'})[selected]
 }
 for(const e of document.querySelectorAll('[data-center]'))e.setAttribute('aria-pressed',String(center&&e.dataset.center===selected))
 for(const e of document.querySelectorAll('[data-shot]'))e.setAttribute('aria-pressed',String(center&&mode==='eye'&&presets[selected][+e.dataset.shot]===shot))
 $('state').textContent=unloaded?'Scene unloaded':(pendingCount?'Loading surroundings…':v?(v.row.lod===2?'Detailed model':v.row.lod===1?'Generated model':'Building outline'):'')
 if(center&&!pendingCount&&v&&v.row.lod!==2&&!comparison())$('state').textContent='Distant model · choose Entry for detail'
 const msg=[]
 if(!unloaded){
  if(failed.size)msg.push('Unavailable · '+Array.from(failed.keys()).slice(0,2).join(', ')+' · retry')
  if(!names.get(selected)?.available&&!meta.places[selected])msg.push('No model for this ID')
  if(!pendingCount&&![...live.values()].some(v=>ground(v.row)))msg.push('Ground missing')
 }
 $('missing').textContent=msg.join(' / ')
}
function retry(){failed.clear();schedule()}
function snapshot(){
 const s=[...live.values()],drawables=s.filter(v=>v.root),info=renderer.info
 const buffers=new Set(),textures=new Set()
 for(const v of s){
  if(v.a)buffers.add(v.a.buffer)
  v.root?.traverse(o=>{
   if(!o.geometry)return
   for(const a of [...Object.values(o.geometry.attributes),o.geometry.index,o.instanceMatrix,o.instanceColor])if(a)buffers.add(a.array.buffer)
   for(const m of [].concat(o.material))for(const t of Object.values(m))if(t?.isTexture)textures.add(t)
  })
 }
 const ts=samples.slice().sort((a,b)=>a-b)
 return {baseline:comparison(),study,prior,mobilePayloads:s.filter(v=>v.delivery).map(v=>[v.row.id,v.delivery]),sourceHashes:s.filter(v=>v.root?.visible).map(v=>[v.row.id,v.row.sha256]),liveHashes:s.filter(v=>v.root?.visible).map(v=>[v.row.id,v.delivery||v.row.sha256]),cuts:s.filter(v=>v.cut).map(v=>v.row.id),siteBodies:siteBodies.length,reflection:bsc.stats(),version:manifest.version,hash,campus,selected,mode,shot,bridge,unloaded,starting,blocked,epoch,
  busy:!!(starting||pending.size||queue.length||scheduled),pending:pending.size+queue.length,active,aborted,discarded,evicted,
  errors:Array.from(failed,([id,f])=>({id,...f})),live:drawables.map(v=>[v.row.id,v.row.lod]),drawn:lastDrawn,
  roots:scene.children.filter(o=>o.userData.runId).map(o=>o.userData.runId),
  staged:[...staged.keys()],collision:s.filter(v=>v.a).map(v=>v.row.id),floors:s.reduce((n,v)=>n+(v.floors?.length||0),0),
  identity:drawables.every(v=>v.root.matrixWorld.equals(new T.Matrix4())),position:cam.position.toArray(),focus:focus().toArray(),
  cell:roundCell(focus().x,focus().z),first,readyAt,log,walkStart,
  timing:{frames:ts.length,fps:num(1000*ts.length/(ts.reduce((a,b)=>a+b,0)||1)),ms50:num(ts[Math.floor(ts.length*.5)]||0),ms95:num(ts[Math.floor(ts.length*.95)]||0)},
  calls:info.render.calls,triangles:info.render.triangles,...info.memory,heap:performance.memory?.usedJSHeapSize,
  bufferBytes:[...buffers].reduce((s,b)=>s+b.byteLength,0),textureEstimate:[...textures].reduce((s,t)=>s+(t.image?.width||0)*(t.image?.height||0)*4*(t.generateMipmaps?4/3:1),0)}
}
function draw(){if(!raf)raf=requestAnimationFrame(render)}
const marker=document.createElement('div')
marker.className='modelLabel';marker.hidden=true;document.body.append(marker)
function projectLabel(){
 const box=live.get(idOf())?.box
 marker.hidden=true
 if(mode!=='orbit'||!box||q.has('review'))return
 const p=box.getCenter(new T.Vector3());p.y=box.max.y;p.project(cam)
 const x=(1+p.x)*innerWidth/2,y=(1-p.y)*innerHeight/2
 if(Math.abs(p.z)>1||y<155||x<65||x>innerWidth-65||y>innerHeight-52)return
 const shortNames={'4152':'Lynton Towers','6432':'IFNH','8313':'Douglass Library','4140':'Quad II · Bldg 1','3123':'Student Activities Center'}
 const name=(touchOnly&&shortNames[selected])||names.get(selected)?.name?.replace(/ LSC$/,'')
 if(!name)return
 if(marker.textContent!==name)marker.textContent=name
 marker.style.left=x+'px';marker.style.top=y+'px';marker.hidden=false
 if(touchOnly){
  const rect=marker.getBoundingClientRect()
  if(rect.left<8||rect.right>innerWidth-8||(rect.right>innerWidth-67&&rect.top<335))marker.hidden=true
 }
}
function render(t){
 raf=0;if(!manifest)return
 if(last&&t>last){samples.push(t-last);if(samples.length>600)samples.shift()}
 if(mode==='eye'&&!starting&&!unloaded&&keys.size){walk(Math.min(.05,last?(t-last)/1000:.016));draw()}
 cam.updateMatrixWorld()
 clip.setFromProjectionMatrix(vp.multiplyMatrices(cam.projectionMatrix,cam.matrixWorldInverse))
 for(const v of live.values()){
  if(v.cull)for(const [o,b] of v.cull)o.visible=clip.intersectsBox(b)
  v.drawn=false;v.env?.update(cam,false)
  if(v.env)v.root.traverse(o=>{if(o.geometry)v.geometries.add(o.geometry)})
 }
 bsc.update(!pending.size&&!queue.length,selected,mode,study)
 renderer.render(scene,cam);projectLabel()
 lastDrawn=[...live.values()].filter(v=>v.drawn).map(v=>[v.row.id,v.row.lod])
 if(!unloaded&&first==null&&lastDrawn.length&&lastDrawn.some(([id])=>id===idOf()||meta.places[selected]&&!names.has(selected)))first=num(now()-start)
 if(!unloaded&&!starting&&!pending.size&&!queue.length&&readyAt==null)readyAt=num(now()-start)
 $('north').firstChild.style.transform='rotate('+cam.rotation.clone().reorder('YXZ').y+'rad)'
 if(t-statsAt>450||!raf){
  statsAt=t;status()
  const s=snapshot()
  $('stats').textContent=(s.timing.fps?Math.round(s.timing.fps)+' fps · ':'')+s.calls+' calls · '+s.triangles.toLocaleString()+' tris'
  $('data').textContent=[s.version,'Cell '+s.cell+' · '+lastDrawn.length+' drawn','First '+(first??'—')+' ms · ready '+(readyAt??'—')+' ms','Frame p50 / p95 · '+s.timing.ms50+' / '+s.timing.ms95+' ms','Buffers + texture estimate '+num((s.bufferBytes+s.textureEstimate)/1e6)+' MB','Heap '+(s.heap?num(s.heap/1e6)+' MB':'unavailable'),'Evicted '+evicted+' · cancelled '+aborted].join('\n')
 }
 last=raf?t:0
}
function framing(){
 const w=canvas.clientWidth,h=canvas.clientHeight
 if(!w||!h)return
 cam.clearViewOffset();cam.aspect=w/h
 if(touchOnly&&h>w&&mode==='orbit'&&selected!=='4160')cam.setViewOffset(w,h,0,Math.round(h*.155),w,h)
 cam.updateProjectionMatrix()
}
function resize(){framing();renderer.setSize(canvas.clientWidth,canvas.clientHeight,false);draw();queueUpdate()}
function handlers(){
 $('collapse').onclick=()=>{
  const closed=$('target').classList.toggle('compact')
  $('collapse').setAttribute('aria-expanded',String(!closed))
  $('collapse').textContent=closed?'+':'−'
 }
 function go(id){
  const i=presets[id][category]
  load(names.get(id).campus,id,undefined,'eye',i)
 }
 function pose(n){category=n;shot=presets[selected][n];switchView('eye')}
 centerUI(go,pose)
 $('campus').onchange=e=>go(meta.centers[e.target.value][2])
 $('building').onchange=e=>presets[e.target.value]?go(e.target.value):load(campus,e.target.value,undefined,mode)
 $('release').onclick=()=>unloaded?load(campus,selected,undefined,mode,shot):clear()
 $('angle').onchange=e=>{
  shot=+e.target.value
  if(presets[selected]?.includes(shot))category=presets[selected].indexOf(shot)
  switchView(presets[selected]?(isHigh(selected,shot)?'orbit':'eye'):mode==='plan'?'orbit':mode)
 }
 $('compare').onclick=()=>{
  if(selected==='4160')study=!study
  else prior=!prior
  failed.clear()
  const u=new URL(location.href)
  for(const [k,on] of [['study',study],['baseline',prior]])if(on)u.searchParams.set(k,'1');else u.searchParams.delete(k)
  history.replaceState(null,'',u)
  // Keep the pose across the swap, including when the old proxy fills a recess.
  keys.clear();schedule();status()
 }
 $('missing').onclick=retry
 $('path').onclick=()=>{bridge=!bridge;const u=new URL(location.href);u.searchParams.set('bridge',bridge?'1':'0');history.replaceState(null,'',u);schedule();status()}
 control.addEventListener('change',()=>{draw();queueUpdate()})
 for(const k of ['eye','orbit','plan'])$(k).onclick=()=>{if(!unloaded)switchView(k)}
 $('north').onclick=()=>{if(!unloaded)switchView('plan')}
 function zoom(f){
  if(unloaded)return
  if(mode==='eye'){cam.fov=T.MathUtils.clamp(cam.fov*f,30,85);cam.updateProjectionMatrix()}
  else{cam.position.sub(control.target).multiplyScalar(f).add(control.target);control.update()}
  draw()
 }
 $('plus').onclick=()=>zoom(.78);$('minus').onclick=()=>zoom(1/.78)
 window.addEventListener('resize',resize)
 window.onkeydown=e=>{
  if(e.target===$('lookup')||unloaded||e.ctrlKey||e.metaKey||e.altKey)return
  if(e.code==='KeyB'&&!e.repeat&&!$('compare').hidden){e.preventDefault();$('compare').click();return}
  if(mode!=='eye')return
  if(e.code==='Escape')switchView('orbit')
  if(['KeyW','KeyA','KeyS','KeyD'].includes(e.code)){keys.add(e.code);draw();e.preventDefault()}
 }
 window.onkeyup=e=>keys.delete(e.code)
 window.onblur=()=>{keys.clear();drag=null}
 for(const b of document.querySelectorAll('[data-k]')){
  b.onpointerdown=e=>{b.setPointerCapture(e.pointerId);keys.add(b.dataset.k);draw()}
  b.onlostpointercapture=()=>keys.delete(b.dataset.k)
 }
 canvas.onpointerdown=e=>{
  if(mode==='eye'&&!unloaded){canvas.setPointerCapture(e.pointerId);drag=[e.clientX,e.clientY]}
 }
 canvas.onpointermove=e=>{
  if(!drag)return
  yaw-=(e.clientX-drag[0])*.005;pitch=T.MathUtils.clamp(pitch-(e.clientY-drag[1])*.005,-1.45,1.45)
  drag=[e.clientX,e.clientY];orient()
 }
 canvas.onlostpointercapture=()=>drag=null
}
async function init(){
 const [records,m,runtime]=await window.RUL.data
 catalog=records;names=new Map(catalog.map(a=>[a.id,a]))
 const buf=await m.arrayBuffer()
 if(await digest(buf)!==hash)throw Error('Manifest changed. Reload.')
 manifest=JSON.parse(new TextDecoder().decode(buf));meta=runtime
 for(const a of manifest.assets){
  if(!groups.has(a.id))groups.set(a.id,[])
  groups.get(a.id).push(a)
  const preview=landmarks[a.id]
  if(preview?.sourceHash===a.sha256)previews.set(a.id,{...a,...preview,qa:null,lod:1,role:'facade',source:'Preview'})
  if(a.kind==='collision')guards.push(a)
 }
 resize();handlers()
 bridge=q.get('bridge')!=='0'
 window.RUN={load,unload:clear,snapshot,view:switchView,retry,resetFrames:()=>{samples=[];last=0},
  probe:(e,n)=>{const x=e-155235,z=187849-n,h=floor(x,z,true);return h&&{...h,hit:hit(x,z,h.H-35)}},
  walkAt:(E,N,heading=0)=>switchView('eye',{E,N,heading}),
  camera:(eye,target)=>{if(mode==='eye')switchView('orbit');cam.position.set(...eye);control.target.set(...target);control.update();schedule()},
  zoom:k=>{if(mode==='eye')return;cam.position.sub(control.target).multiplyScalar(k).add(control.target);control.update();schedule()}}
 const id=q.get('building')||(!q.has('campus')?'3834':null),key=q.get('campus')||names.get(id)?.campus||'livingston'
 const target=id||meta.centers[key][2]
 load(key,target,undefined,q.get('view')||(presets[target]?'eye':'orbit'),q.get('shot')||q.get('angle')||presets[target]?.[1])
}
init().catch(e=>{$('state').textContent='Preview unavailable · '+e.message;console.error(e)})
