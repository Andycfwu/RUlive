import * as T from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'
import {campusLight,batchFacades} from '../../master-round-5/review/campus.js'
const $=id=>document.getElementById(id)
const canvas=$('canvas'),r=new T.WebGLRenderer({canvas,antialias:true,powerPreference:'high-performance'})
const scene=new T.Scene(),camera=new T.PerspectiveCamera(42,1,.14,2400),controls=new OrbitControls(camera,canvas)
const views={
 site:['Whole site',[73,420,731],[0,1,226],45,'Compare the south and west extensions with the original ground.'],
 dining:['Dining Commons',[83,32,299],[12,4,266],47,'Dining and Club use provisional levels. The bridge study is excluded.'],
 beck:['Beck Hall',[-56,30,233],[-104,5,284],50,'The upper walk meets the stone landing. The lower notch remains closed.'],
 tillett:['Tillett Hall',[100,52,333],[197,8,409],42,'Ground follows the slope. Door and loading locations remain open.'],
 business:['Business School',[-145,43,325],[-217,10,248],46,'Road edges and angled support seats are provisional.'],
}
for(const [id,label,src,desc] of [
 ['entry','Dining doors','4176-dining','Brick replaces the lawn at the Dining doors. The building still carries its Round 2 lettering.'],
 ['club','Club doors','4176-club-near','Provisional approach. Existing tree retained for review.'],
 ['fork','Beck landing','4145-High','Check where the walk meets the front of the raised landing.'],
 ['notch','Beck lower end','4145-FullNotch','The closed wall is preserved until the entrance can be located.'],
 ['towers','Tillett corner','4146-Towers','Compare the caps and the ground line at the return.'],
 ['parking','Tillett parking','4146-Parking','Trial apron. Loading doors and the canopy study are excluded.'],
 ['span','Under 100 Rock','4181-RoadSW','Modelled span with provisional road width. Curb positions are unverified.'],
 ['lobby','100 Rock lobby','4181-Threshold','Check the paired landings at the glazed entrance.']
]){
 const {eye,target,fov}=CAMS[src];views[id]=[label,eye,target,fov,desc]
}
const keys=Object.keys(views)
let model,oldGround,changed=[],current='site',moving=false,frame
scene.background=new T.Color(0xdce9f1)
scene.fog=new T.Fog(0xe0e9ec,460,1900)
scene.add(new T.HemisphereLight(0xe7f0ff,0xfff7eb,1.89))
const sun=new T.DirectionalLight(0xfff6e9,2.39)
sun.target.position.set(0,1,206)
sun.position.copy(new T.Vector3(5.17,126,143).applyAxisAngle(new T.Vector3(0,1,0),.36).normalize().multiplyScalar(610)).add(sun.target.position)
sun.castShadow=true;sun.shadow.mapSize.set(2048,2048)
Object.assign(sun.shadow.camera,{left:-396,right:396,top:360,bottom:-360,near:5,far:1240})
sun.shadow.camera.updateProjectionMatrix();sun.shadow.normalBias=.055;sun.shadow.bias=-.00021;sun.shadow.autoUpdate=false
r.shadowMap.enabled=true;r.shadowMap.type=T.PCFSoftShadowMap
scene.add(sun,sun.target)
const floor=new T.Mesh(new T.PlaneGeometry(4000,4000),new T.MeshStandardMaterial({color:0xeaeae6}))
floor.rotation.x=-Math.PI/2;floor.position.y=-15;scene.add(floor)
controls.minDistance=.9;controls.maxDistance=1000;controls.maxPolarAngle=Math.PI*.517
function draw(){
 if(!model||frame)return
 frame=requestAnimationFrame(()=>{frame=0;r.render(scene,camera);canvas.dataset.camera=current;canvas.dataset.expanded=String(!oldGround.visible)})
}
function resize(){
 r.setPixelRatio(Math.min(devicePixelRatio,moving?.78:1.55))
 r.setSize(innerWidth,innerHeight,false);camera.aspect=innerWidth/innerHeight;camera.updateProjectionMatrix();draw()
}
function view(key){
 if(!views[key])key='site'
 current=key
 const [name,eye,goal,fov,info]=views[key]
 camera.position.fromArray(eye);controls.target.fromArray(goal)
 camera.fov=innerWidth<650?Math.min(fov+19,84):fov
 camera.updateProjectionMatrix();controls.update()
 $('info').textContent=info;$('pick').value=key
 for(const b of $('rail').children)b.setAttribute('aria-pressed',String(b.dataset.key===key))
 history.replaceState(null,'','#'+key)
 draw()
}
function expanded(on){
 for(const n of changed)n.visible=on
 oldGround.visible=!on
 for(const k of ['before','after'])$(k).setAttribute('aria-pressed',String(on===(k==='after')))
 sun.shadow.needsUpdate=true;draw()
}
function parse(b64){return new GLTFLoader().parseAsync(Uint8Array.from(atob(b64),x=>x.charCodeAt(0)).buffer,'')}
async function init(){
 const [a,b]=await Promise.all([parse(NEW),parse(OLD)])
 model=a.scene;oldGround=b.scene
 scene.add(model,oldGround)
 changed=model.children.filter(n=>/^Terrain \/ (Fit |South Lawns|South Walkways)/.test(n.userData.name))
 if(changed.length!==8)throw Error('Layer names '+changed.length)
 batchFacades(model)
 for(const layer of [model,oldGround])layer.traverse(n=>{
  if(!n.isMesh)return
  n.receiveShadow=true
  n.castShadow=!/^(Terrain|Streets|Paths)/.test(n.userData.name||n.name)
  if(n.material.transmission)n.material.transmission=0
  if(n.material.map)n.material.map.anisotropy=Math.min(4,r.capabilities.getMaxAnisotropy())
  if(n.material.name==='Paint'){n.material.polygonOffset=true;n.material.polygonOffsetFactor=-1;n.material.polygonOffsetUnits=-2}
  if((n.userData.name||'').startsWith('Trees review'))n.visible=false
 })
 campusLight(model)(true)
 for(const [i,key] of keys.entries()){
  $('pick').append(new Option(views[key][0],key))
  if(i<5){
   const n=document.createElement('button');n.textContent=views[key][0];n.dataset.key=key;n.onclick=()=>view(key);$('rail').append(n)
  }
 }
 $('pick').onchange=e=>view(e.target.value)
 $('before').onclick=()=>expanded(false);$('after').onclick=()=>expanded(true)
 $('reset').onclick=()=>view(current)
 $('next').onclick=()=>view(keys[(keys.indexOf(current)+1)%keys.length])
 $('prev').onclick=()=>view(keys[(keys.indexOf(current)+keys.length-1)%keys.length])
 window.addEventListener('keydown',e=>{if(e.target.tagName==='SELECT')return
 if(e.key==='ArrowRight')$('next').click()
 if(e.key==='ArrowLeft')$('prev').click()
 if(e.key.toLowerCase()==='g')expanded(oldGround.visible)})
 window.onresize=resize;window.onhashchange=()=>view(location.hash.slice(1))
 controls.addEventListener('change',draw)
 controls.addEventListener('start',()=>{moving=true;resize()})
 controls.addEventListener('end',()=>{moving=false;resize()})
 resize();expanded(true);view(location.hash.slice(1));$('loading').hidden=true
}
init().catch(e=>{$('loading').textContent='Unable to load the review. '+e.message;console.error(e)})
