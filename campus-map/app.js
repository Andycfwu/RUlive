import * as T from 'three'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {campusLight,batchFacades} from '../master-round-5/review/campus.js'
import {glazing} from '../master-round-5/review/reflections.js'
import {terrainFinish,relief,evening} from './lighting.js'
import {arcade} from './carr.js'
import {outdoors} from './outdoors.js'
import {icon} from './icons.js'
const $=id=>document.getElementById(id),canvas=$('scene'),vec=p=>new T.Vector3(...p)
const params=new URLSearchParams(location.search), scene=new T.Scene()
const camera=new T.PerspectiveCamera(45,1,.12,12000), ray=new T.Raycaster()
let environment,carr,controls,renderer,model,bridge,mirrors,lamps,places,edition,version,selected='',shot=0,mode='orbit',solo=false,dusk=false
let frame=0,tween=null,moving=false,toastTimer=0,drag=null,yaw=0,pitch=0,last=0,held=new Set(),saved
const surfaces=[],gardenDeck=[],roots={},markers=[],groundRay=new T.Raycaster()
const sun=new T.DirectionalLight(0xfff5df,2.12),ambient=new T.HemisphereLight(0xe7f0ff,0xf9ebe1,1.63)
const plane=new T.Mesh(new T.PlaneGeometry(4200,4200),new T.MeshBasicMaterial({color:0xe6ecee}))
plane.rotation.x=-Math.PI/2;plane.position.y=-11;scene.add(plane,ambient,sun,sun.target)
scene.fog=new T.Fog(0xe6ecee,680,2600)
const pressed=(id,on)=>$(id).setAttribute('aria-pressed',String(on))
const streetPoint=(u,v,h)=>{const a=36.4*Math.PI/180,c=Math.cos(a),s=Math.sin(a);return vec([65+u*c+v*s,h-35,4+u*s-v*c])}
const point=new T.Mesh(new T.SphereGeometry(1,18,12),new T.MeshBasicMaterial({color:0xce1a37,depthTest:false}))
point.visible=false;point.renderOrder=90;scene.add(point)
function toast(text,time=3700){
 clearTimeout(toastTimer);$('notification').textContent=text;$('notification').hidden=false
 toastTimer=setTimeout(()=>{$('notification').hidden=true;point.visible=false;draw()},time)
}
function day(){
 pressed('dusk',dusk)
 sun.intensity=dusk?.12:2.16;ambient.intensity=dusk?.58:1.6
 ambient.color.setHex(dusk?0x99b6fc:0xe7f0ff);ambient.groundColor.setHex(dusk?0x82778b:0xf9ebe1)
 scene.background=new T.Color(dusk?0x415575:0xdce9f1);scene.fog.color.setHex(dusk?0x435674:0xe0e9ec)
 plane.material.color.setHex(dusk?0x263449:0xe4ebec)
 $('location').classList.toggle('dark',dusk);draw()
}
function shadow(){
 const g=controls.target
 const span=mode==='walk'?43:Math.max(45,Math.min(480,camera.position.distanceTo(g)*.86))
 sun.target.position.copy(g);sun.position.set(-.45,.92,.47).multiplyScalar(600).add(g)
 Object.assign(sun.shadow.camera,{left:-span,right:span,top:span,bottom:-span,near:3,far:1300})
 sun.shadow.normalBias=span>180?.06:.016;sun.shadow.bias=span>180?-.00018:-.00003
 sun.shadow.camera.updateProjectionMatrix();sun.shadow.needsUpdate=true
}
function layers(){
 for(const [k,n] of Object.entries(roots)){
  const planting=k.startsWith('Trees /')||k.endsWith(' Planting')
  n.visible=solo?k==='RUL_'+selected:(!k.startsWith('Trees review')&&(!planting||$('trees').checked))
 }
 bridge.visible=!solo&&$('bridge').checked
 for(const m of surfaces)m.material=$('contours').checked?relief:m.base
 pressed('solo',solo);shadow();draw()
}
function layoutPins(){
 const rects=[]
 for(const {id,button,p} of markers){
  const q=p.clone().project(camera)
  const hide=solo||mode==='walk'||!$('names').checked||Math.abs(q.z)>1||Math.abs(q.x)>1||Math.abs(q.y)>1||
    (mode!=='map'&&camera.position.distanceTo(p)<80)||(selected&&mode!=='map'&&camera.position.distanceTo(controls.target)<65)
  button.hidden=hide
  if(hide)continue
  const x=(q.x+1)*innerWidth/2,y=(1-q.y)*innerHeight/2
  const w=button.offsetWidth,h=button.offsetHeight
  // Keep the dot on its building. Offer several label anchors in crowded areas.
  let box
  for(const [shift,offset] of [[0,14],[0,-14],[-.54,10],[.54,10],[-.54,-10],[.54,-10],
    [0,h+20],[0,-h-20],[-.86,24],[.86,24],[-.86,-24],[.86,-24],
    [0,2*h+26],[0,-2*h-26],[-.65,h+36],[.65,h+36],[-.65,-h-36],[.65,-h-36],
    [0,3*h+30],[0,-3*h-30],[0,4*h+34],[0,-4*h-34]]){
   const l=Math.max(6,Math.min(innerWidth-w-6,x-w/2+w*shift)),t=offset>0?y-h-offset:y-offset
   if(t<70||t+h>=innerHeight-62||(selected&&l<296&&t+h>innerHeight-(innerWidth<=940?240:175)))continue
   if(rects.some(r=>l<r[2]+4&&l+w>r[0]-4&&t<r[3]+5&&t+h>r[1]-5))continue
   box=[l,t,l+w,t+h];break
  }
  if(!box){button.hidden=true;continue}
  rects.push(box)
  const [l,t]=box,ax=T.MathUtils.clamp(x-l,10,w-10),ay=y>t?h:0
  const dx=x-l-ax,dy=y-t-ay
  button.style.left=Math.round(l)+'px';button.style.top=Math.round(t)+'px'
  for(const [key,v] of Object.entries({ax,ay,anchor:x-l,dot:y-t,lead:Math.hypot(dx,dy)}))
   button.style.setProperty('--'+key,v+'px')
  button.style.setProperty('--tilt',Math.atan2(-dx,dy)+'rad')
  button.classList.toggle('active',id===selected)
 }
}
function draw(){if(model&&!frame)frame=requestAnimationFrame(render)}
function render(t){
 frame=0
 if(renderer.getContext().isContextLost())return
 if(tween){
  const k=Math.min(1,(t-tween.time)/tween.ms),u=k*k*(3-2*k)
  camera.position.lerpVectors(tween.eye,tween.end,u);controls.target.lerpVectors(tween.from,tween.target,u)
  camera.position.y+=Math.sin(Math.PI*k)*tween.lift
  camera.fov=T.MathUtils.lerp(tween.fov,tween.zoom,u);camera.updateProjectionMatrix();controls.update()
  if(k<1)draw();else{tween=null;shadow();quality(false)}
 }
 if(mode==='walk'&&held.size){
  const dt=Math.min(.12,(t-last)/1000)
  const x=Number(held.has('d'))-Number(held.has('a')),z=Number(held.has('w'))-Number(held.has('s'))
  const amount=(held.has('shift')?11:3.6)*dt/Math.max(1,Math.hypot(x,z))
  const p=camera.position,nx=p.x+(x*Math.cos(yaw)-z*Math.sin(yaw))*amount,nz=p.z-(z*Math.cos(yaw)+x*Math.sin(yaw))*amount
  const steps=environment?Math.max(1,Math.ceil(Math.abs(amount)/.155)):1
  const dx=(nx-p.x)/steps,dz=(nz-p.z)/steps
  canvas.dataset.blocked=''
  for(let i=0;i<steps;i++){
   const u=p.x+dx,v=p.z+dz,h=floorAt(u,v)
   if(h==null){canvas.dataset.blocked='edge';break}
   if(environment){
    const stop=Math.abs(h+1.68-p.y)>.245?'grade':environment.hit(u,v,h)
    if(stop){canvas.dataset.blocked=stop;break}
   }
   p.set(u,h+1.68,v)
  }
  look();draw()
 }
 last=t
 const distance=camera.position.distanceTo(controls.target)
 const near=distance>800?1:.12
 if(camera.near!==near){camera.near=near;camera.updateProjectionMatrix()}
 scene.fog.near=Math.max(680,distance*1.05)
 scene.fog.far=scene.fog.near+1950
 camera.updateMatrixWorld()
 environment?.update(camera,$('contours').checked)
 mirrors(camera,!solo,moving)
 lamps(dusk&&!solo)
 carr?.(camera,!solo&&!$('contours').checked,moving,dusk)
 renderer.render(scene,camera)
 canvas.dataset.calls=renderer.info.render.calls;canvas.dataset.triangles=renderer.info.render.triangles
 const dir=camera.getWorldDirection(new T.Vector3())
 $('compass').style.transform='rotate('+Math.atan2(dir.x*-1,-dir.z)+'rad)'
 layoutPins()
 if(mode==='walk')canvas.dataset.eye=camera.position.toArray().map(v=>v.toFixed(3)).join(',')
 canvas.dataset.ready=version;canvas.dataset.mode=mode;canvas.dataset.place=selected;canvas.dataset.shot=shot;canvas.dataset.busy=!!tween
 $('start').hidden=true
}
function quality(low){
 moving=low
 const ratio=Math.min(devicePixelRatio,low?.78:1.6,Math.sqrt(3800000/(innerWidth*innerHeight)))
 if(renderer.getPixelRatio()!==ratio)renderer.setPixelRatio(ratio)
 if(canvas.width!==Math.floor(innerWidth*ratio)||canvas.height!==Math.floor(innerHeight*ratio))renderer.setSize(innerWidth,innerHeight,false)
 draw()
}
function resize(){
 $('search').placeholder=innerWidth<630?'Find a place':'Find a building or place'
 camera.aspect=innerWidth/innerHeight;camera.updateProjectionMatrix();quality(false)
}
function fly(eye,goal,fov,instant=false){
 point.visible=false
 const end=vec(eye),target=vec(goal)
 if(instant||window.matchMedia('(prefers-reduced-motion: reduce)').matches){
  tween=null;controls.target.copy(target);camera.position.copy(end);camera.fov=fov;camera.updateProjectionMatrix();controls.update()
  shadow();quality(false);return
 }
 tween={eye:camera.position.clone(),end,target,from:controls.target.clone(),fov:camera.fov,zoom:fov,
  time:performance.now(),ms:540,lift:Math.min(90,camera.position.distanceTo(end)*.23)}
 quality(true)
}
let priorTrees
function changeMode(next){
 if(priorTrees!==undefined){
  $('trees').checked=priorTrees;priorTrees=undefined
 }
 clearTimeout(toastTimer);$('notification').hidden=true;point.visible=false
 mode=next;held.clear();drag=null;controls.enabled=mode!=='walk';controls.enableRotate=mode==='orbit'
 controls.mouseButtons.LEFT=mode==='map'?T.MOUSE.PAN:T.MOUSE.ROTATE
 controls.touches.ONE=mode==='map'?T.TOUCH.PAN:T.TOUCH.ROTATE
 $('pad').hidden=mode!=='walk';$('location').hidden=mode==='walk'
 for(const k of ['walk','map','orbit'])pressed(k,k===next)
}
function info(){
 const p=places[selected]
 $('location').classList.toggle('selected',!!p)
 $('category').textContent=p?(p.no?'Building '+p.no:'Outdoor space'):'Rutgers University'
 $('place').textContent=p?.title||'Livingston Campus'
 $('solo').hidden=!p?.no
 $('note').hidden=true
 if(p){
  $('shot').replaceChildren(...p.views.map(([label],i)=>new Option(label,i)))
  $('shot').value=shot
  $('angle').textContent=p.views[shot][0]
  if(selected==='BECK'&&shot===4&&!roots['Site7 / Beck Ramp']){
   $('note').textContent='The lawn crosses this trial doorway by 2.68 m. Toggle Isolate to compare.';$('note').hidden=false
  }
 }
 history.replaceState(null,'',location.pathname+location.search+(p?'#'+selected+'/'+shot:'#home'))
}
function visit(id='',index=0,instant=false){
 if(!Object.hasOwn(places,id))id=''
 selected=id;const p=places[id]
 shot=p&&p.views[index]?Number(index):0
 changeMode('orbit');solo=selected==='BECK'&&shot===4&&!roots['Site7 / Beck Ramp']
 dismiss();info()
 if(p){
  const [label,eye,target,fov]=p.views[shot]
  if(['Underpass','Bridge crossing'].includes(label))$('bridge').checked=true
  if(label==='From Carr'&&selected==='TILLETT'){
   $('note').textContent='Left toward Lucy Stone · Right to 53 Avenue E · Lawn ahead at the circle'
   $('note').hidden=false
  }
  if(label==='Ramp overview'){
   priorTrees=$('trees').checked;$('trees').checked=false
   $('note').textContent='Planting is hidden for this angle. Show it in Layers.';$('note').hidden=false
  }
  const mult=shot===0||label==='Ramp overview'?Math.max(1,1.22/camera.aspect):1
  const at=vec(eye).sub(vec(target)).multiplyScalar(mult).add(vec(target))
  fly(at.toArray(),target,innerWidth<620&&shot?Math.max(label==='Library entrance'?81:64,fov):fov,instant)
 }else{
  const t=[25,4,225],scale=Math.max(1,1.35/camera.aspect)
  fly([-402,450,448].map((v,i)=>v*scale+t[i]),t,45,instant)
 }
 layers()
}
function plan(){
 changeMode('map');selected='';shot=0;solo=false;info();layers()
 const height=Math.max(815,745/camera.aspect),fov=35
 fly([40,height/2/Math.tan(fov*Math.PI/360),207.1],[40,0,207],fov,true)
}
function zoom(f){
 if(mode==='walk'){camera.fov=T.MathUtils.clamp(camera.fov*f,35,85);camera.updateProjectionMatrix();draw();return}
 tween=null;const d=camera.position.sub(controls.target)
 d.setLength(T.MathUtils.clamp(d.length()*f,1,controls.maxDistance)).add(controls.target)
 controls.update();shadow();quality(false)
}
function floorAt(x,z){
 groundRay.set(new T.Vector3(x,30,z),new T.Vector3(0,-1,0))
 const surface=groundRay.intersectObjects(surfaces,false)[0]
 // The timber slats have open joints. Probe along the deck so a foot
 // over a joint still rests on a board, never on the channel below.
 if(gardenDeck.length&&!gardenDeck.includes(surface?.object)&&x>124&&x<133&&z>17&&z<51){
  let h=surface?.point.y
  for(const offset of [-.024,.024]){
   groundRay.ray.origin.z=z+offset
   const board=groundRay.intersectObjects(gardenDeck,false)[0]
   if(board&&(h==null||board.point.y>h))h=board.point.y
  }
  return h
 }
 return surface?.point.y
}
function look(){
 camera.rotation.set(pitch,yaw,0,'YXZ')
 camera.getWorldDirection(controls.target).multiplyScalar(7).add(camera.position)
 if(sun.target.position.distanceTo(controls.target)>18)shadow()
 draw()
}
function walk(){
 if(mode==='walk')return
 tween=null
 const p=places[selected],spot=p?p.views[shot||1]:places.green.views[2]
 const dir=vec(spot[2]).sub(vec(spot[1]))
 let start=vec(spot[1])
 if(!solo&&mode==='orbit'&&camera.position.distanceTo(controls.target)<48&&camera.position.y<10){
  start=camera.position.clone();camera.getWorldDirection(dir)
 }
 let h=floorAt(start.x,start.z)
 if(h==null||solo){
  const safe=p?p.views[1]:places.green.views[2];start=vec(safe[1]);dir.copy(vec(safe[2])).sub(start)
  h=floorAt(start.x,start.z)
 }
 if(h==null){toast('Choose a paved location to start walking.');return}
 saved=[camera.position.toArray(),controls.target.toArray(),camera.fov,mode,solo]
 changeMode('walk');solo=false
 camera.position.set(start.x,h+1.68,start.z)
 yaw=Math.atan2(-dir.x,-dir.z);pitch=0;camera.fov=66;camera.updateProjectionMatrix()
 look();layers();quality(false)
 toast('Drag to look around. Use the pad or WASD to move.')
}
function orbit(){
 if(mode==='walk'&&saved&&saved[3]==='orbit'){
  changeMode('orbit');solo=saved[4];layers();fly(saved[0],saved[1],saved[2],true);return
 }
 if(mode==='map'){
  const t=controls.target.clone(),r=Math.min(675,camera.position.distanceTo(t)*.34)
  changeMode('orbit');fly(t.clone().add(vec([-.58,.66,.48]).multiplyScalar(r)).toArray(),t.toArray(),45,true);return
 }
 visit(selected,shot)
}
function dismiss(){
 $('results').hidden=$('settings').hidden=$('instructions').hidden=true
 $('search').value='';$('search').blur()
 pressed('layers',false);pressed('help',false)
}
let focus=-1,items=[]
function search(){
 const normalize=s=>s.toLowerCase().replace(/[’']/g,'')
 const q=normalize($('search').value.trim())
 items=[]
 $('results').scrollTop=0
 for(const [id,p] of Object.entries(places)){
  const matches=normalize(p.title+' '+p.no+' '+id+' '+p.tags).includes(q)
  const carrView=id==='CARR'&&roots['Site7 / Carr Brick']&&/^carr (?:library )?/.test(q)
  const towerView=id==='TILLETT'&&roots['Site7 / Tillett Walk']&&/^tillett (?:hall )?/.test(q)
  const lucyView=id==='LSH'&&roots['Site7 / Lucy Ring']&&/^lucy stone (?:hall )?/.test(q)
  const rockView=id==='RBS'&&roots['Site7 / Rock Pavers']&&/^(?:rbs|(?:rutgers )?business school|100 rock) /.test(q)
  const courtPrefix=['A','B','C'].includes(id)&&roots['Site7 / ABC Sand']&&new RegExp('^(?:livingston )?(?:apartments? )?'+id.toLowerCase()+' ')
  const part=courtPrefix&&courtPrefix.test(q)?q.replace(courtPrefix,''):rockView?q.replace(/^(?:rbs|(?:rutgers )?business school|100 rock) /,''):lucyView?q.replace(/^lucy stone (?:hall )?/,''):carrView?q.replace(/^carr (?:library )?/,''):towerView?q.replace(/^tillett (?:hall )?/,''):q
  const view=p.views.findIndex(([v],i)=>i>0&&part&&normalize(v).includes(part))
  if(matches||view>0)items.push({id,index:view>0&&q.length>2&&!p.title.toLowerCase().includes(q)?view:0,p})
 }
 if(q)items.sort((a,b)=>{
  const first=m=>(m.p.title.toLowerCase().includes(q)||q===m.id.toLowerCase()||m.p.no===q)?0:m.index?2:1
  return first(a)-first(b)
 })
 focus=0;$('results').hidden=false
 $('results').replaceChildren(...items.map(({id,index,p},i)=>{
  const b=document.createElement('button');b.innerHTML=icon(p.no?'building':'pin')
  b.append(index?p.views[index][0]:p.title)
  const tag=document.createElement('span');tag.textContent=index?p.title:p.no||'Outdoors';b.append(tag)
  b.classList.toggle('focus',i===0);b.onclick=()=>visit(id,index);return b
 }))
 if(!items.length)$('results').textContent='No match. Try a building number or name.'
}
function handlers(){
 $('search').oninput=search
 $('search').onfocus=()=>{$('instructions').hidden=$('settings').hidden=true;pressed('layers',false);pressed('help',false);search()}
 for(const [id,panel] of [['layers','settings'],['help','instructions']])$(id).onclick=()=>{
  const was=$(panel).hidden;dismiss();$(panel).hidden=!was;pressed(id,was)
 }
 document.addEventListener('pointerdown',e=>{if(!e.target.closest('.pop,#layers,#help,#brand'))dismiss()})
 for(const k of ['trees','bridge','names','contours'])$(k).onchange=()=>{
  if(k==='trees'&&priorTrees!==undefined){priorTrees=undefined;$('note').hidden=true}
  if(k==='bridge'&&$('bridge').checked&&solo)isolate(false)
  layers()
  if(k==='contours'&&$('contours').checked)toast('Terrain contours every 0.5 m · NAVD88')
 }
 function isolate(on){
  solo=on
  if(selected==='BECK'&&shot===4&&!roots['Site7 / Beck Ramp']){
   const [,eye,target,fov]=places.BECK.views[4]
   const at=on?eye:[eye[0],(floorAt(eye[0],eye[2])??2)+1.68,eye[2]]
   fly(at,on?target:[target[0],2.3,target[2]],fov,true)
  }
  layers()
 }
 $('solo').onclick=()=>isolate(!solo)
 $('dusk').onclick=()=>{dusk=!dusk;day()}
 $('inspect').onchange=()=>{dismiss();toast($('inspect').checked?'Tap the model to read coordinates.':'Select a building to explore.')}
 $('reset').onclick=()=>visit(selected,shot,true)
 $('home').onclick=$('close').onclick=$('logo').onclick=()=>visit('',0,mode!=='orbit')
 $('prev').onclick=()=>{const n=places[selected].views.length;visit(selected,(shot+n-1)%n)}
 $('next').onclick=()=>visit(selected,(shot+1)%places[selected].views.length)
 $('shot').onchange=e=>{e.target.blur();visit(selected,+e.target.value)}
 $('walk').onclick=walk;$('map').onclick=plan;$('orbit').onclick=orbit
 $('compass').onclick=()=>{
  if(mode==='walk'){yaw=0;look();return}
  const v=camera.position.clone().sub(controls.target)
  fly(controls.target.clone().add(vec([0,v.y,Math.hypot(v.x,v.z)])).toArray(),controls.target.toArray(),camera.fov,true)
 }
 $('plus').onclick=()=>zoom(.72);$('minus').onclick=()=>zoom(1/.72)
 if(!document.fullscreenEnabled)$('full').hidden=true
 $('full').onclick=()=>document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen()
 const moveKey=e=>({ArrowUp:'w',ArrowDown:'s',ArrowLeft:'a',ArrowRight:'d'})[e.key]||e.key.toLowerCase()
 function press(k){
  if(!held.size)last=performance.now()
  held.add(k);quality(true)
 }
 function release(k){held.delete(k);if(!held.size)quality(false)}
 for(const b of document.querySelectorAll('[data-dir]')){
  b.onpointerdown=e=>{b.setPointerCapture(e.pointerId);press(b.dataset.dir)}
  b.onlostpointercapture=()=>release(b.dataset.dir)
 }
 window.onkeydown=e=>{
  if(e.metaKey||e.ctrlKey||e.altKey)return
  if(e.key==='Escape'){
   if(!$('results').hidden||!$('instructions').hidden||!$('settings').hidden)dismiss()
   else if(mode==='walk')orbit();else if(solo)isolate(false);else visit()
   return
  }
  if(e.target===$('search')){
   if(e.key==='Enter'&&items[focus])visit(items[focus].id,items[focus].index)
   if(['ArrowUp','ArrowDown'].includes(e.key)&&items.length){
    e.preventDefault();focus=(items.length+focus+(e.key==='ArrowDown'?1:-1))%items.length
    Array.from($('results').children).forEach((b,i)=>b.classList.toggle('focus',i===focus))
    $('results').children[focus].scrollIntoView({block:'nearest'})
   }
   return
  }
  if(e.target.tagName==='SELECT')return
  const k=moveKey(e)
  if(k==='/'){e.preventDefault();$('search').focus()}
  if(k==='h')visit('',0,true)
  if(k==='+'||k==='=')zoom(.8);if(k==='-')zoom(1.25)
  if(!['w','a','s','d','shift'].includes(k))return
  if(mode==='walk'){e.preventDefault();if(!e.repeat)press(k);return}
  if(k==='shift')return
  const dir=vec([0,0,0]);camera.getWorldDirection(dir);dir.y=0;dir.normalize()
  if(k==='d'||k==='a')dir.applyAxisAngle(vec([0,1,0]),-Math.PI/2)
  dir.multiplyScalar((k==='a'||k==='s'?-1:1)*camera.position.distanceTo(controls.target)*.018)
  controls.target.add(dir);camera.position.add(dir);controls.update();draw()
 }
 window.onkeyup=e=>{if(mode==='walk')release(moveKey(e))}
 window.onblur=()=>{held.clear();drag=null;quality(false)}
 const pick=e=>{
  ray.setFromCamera({x:2*e.clientX/innerWidth-1,y:1-2*e.clientY/innerHeight},camera)
  return ray.intersectObjects([...model.children,bridge].filter(n=>n.visible),true)[0]
 }
 let down=null,pointers=new Set()
 canvas.addEventListener('pointerdown',e=>{
  pointers.add(e.pointerId)
  down=pointers.size===1&&e.button===0?[e.clientX,e.clientY]:null
  if(mode==='walk'){canvas.setPointerCapture(e.pointerId);drag=[e.clientX,e.clientY];quality(true)}
 })
 canvas.addEventListener('pointermove',e=>{
  if(!drag||mode!=='walk')return
  yaw-=(e.clientX-drag[0])*.004;pitch=T.MathUtils.clamp(pitch-(e.clientY-drag[1])*.004,-1.4,1.4)
  drag=[e.clientX,e.clientY];look()
 })
 canvas.addEventListener('pointercancel',e=>{pointers.delete(e.pointerId);down=drag=null;quality(false)})
 canvas.addEventListener('pointerup',e=>{
  pointers.delete(e.pointerId);drag=null
  if(mode==='walk'&&!held.size)quality(false)
  if(!down||Math.hypot(e.clientX-down[0],e.clientY-down[1])>4)return
  down=null
  if(!$('inspect').checked&&mode==='walk')return
  const h=pick(e);if(!h)return
  if($('inspect').checked){
   const p=h.point;point.position.copy(p);point.scale.setScalar(Math.max(.04,h.distance/275));point.visible=true
   toast('E '+(155235+p.x).toFixed(2)+' · N '+(187849-p.z).toFixed(2)+' · H '+(35+p.y).toFixed(2)+' m',6800);draw();return
  }
  let root=h.object;while(root.parent&&root.parent!==model)root=root.parent
  const id=root.name.replace('RUL_','')
  if(places[id]&&selected!==id)visit(id,0,mode==='map')
 })
 canvas.ondblclick=e=>{
  if(mode==='walk'||$('inspect').checked||tween)return
  const h=pick(e);if(!h)return
  const to=h.point,dir=camera.position.clone().sub(controls.target)
  fly(to.clone().add(dir.setLength(Math.max(3,dir.length()*.38))).toArray(),to.toArray(),camera.fov,mode==='map')
 }
 controls.addEventListener('start',()=>{tween=null;quality(true)})
 controls.addEventListener('end',()=>{shadow();quality(false)})
 controls.addEventListener('change',draw)
 window.onresize=resize
 canvas.addEventListener('webglcontextlost',e=>{
  e.preventDefault();$('start').hidden=false;$('msg').textContent='Graphics paused. Reload to continue.';$('retry').hidden=false
 })
 canvas.addEventListener('webglcontextrestored',()=>location.reload())
 window.onhashchange=()=>jump()
}
function jump(){
 const [id,n]=location.hash.slice(1).split('/')
 visit(id,+n||0,true)
}
async function init(){
 const response=async url=>(await fetch(url)).json()
 const [list,all]=await Promise.all([response('/versions'),response('/places.json')])
 places=all;edition=list.find(v=>v.id===params.get('v'))||list[0];version=edition.id
 $('edition').textContent=edition.name
 for(const el of [$('version'),$('compact')]){
  el.replaceChildren(...list.map(v=>new Option(v.name,v.id)));el.value=version
  el.onchange=()=>{const url=new URL(location.href);url.searchParams.set('v',el.value);location.href=url}
 }
 const path='/model/'+version+'/'
 $('download').href=path+'campus.glb'
 renderer=new T.WebGLRenderer({canvas,antialias:true,powerPreference:'high-performance'})
 renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFSoftShadowMap
 sun.castShadow=true;sun.shadow.mapSize.set(2048,2048);sun.shadow.autoUpdate=false
 controls=new OrbitControls(camera,canvas)
 controls.minDistance=1;controls.maxDistance=10000;controls.maxPolarAngle=Math.PI*.54;controls.screenSpacePanning=false
 controls.zoomToCursor=true
 const loader=new GLTFLoader()
 const [campus,study]=await Promise.all([loader.loadAsync(path+'campus.glb',e=>{
  $('bar').value=e.total?90*e.loaded/e.total:0
  $('msg').textContent=e.loaded===e.total?'Preparing buildings…':'Loading campus · '+Math.round(e.loaded/1e6)+' MB'
 }),loader.loadAsync(path+'bridge.glb')])
 model=campus.scene;bridge=study.scene;scene.add(model,bridge)
 batchFacades(model)
 for(const root of model.children){
  const name=root.userData.name||root.name;roots[name]=root
  if(/^(Terrain|Paths|Streets|Site7|Commons|Facade [BC] \/ Passage)/.test(name)&&!/Datum|Furnishings|Seating|Lights|Shelter| Planting$|faces|skirt|Cut edge/.test(name)){
   root.traverse(m=>{if(m.isMesh){surfaces.push(m);m.base=m.material}})
  }
 }
 for(const group of [model,bridge])group.traverse(m=>{
  if(!m.isMesh)return
  m.receiveShadow=true;m.castShadow=!/^(Terrain|Streets|Paths)/.test(m.userData.name||m.name)
  if(m.material.map)m.material.map.anisotropy=Math.min(4,renderer.capabilities.getMaxAnisotropy())
  if(m.material.transmission)m.material.transmission=0
  if(m.material.name==='Paint')Object.assign(m.material,{polygonOffset:true,polygonOffsetFactor:-1,polygonOffsetUnits:-2})
 })
 terrainFinish(model);campusLight(model)(true);mirrors=glazing(renderer,model,streetPoint)
 lamps=evening(scene,camera,controls,['current','plaza'].includes(version)||!!roots['Commons / Green Lights'],!!roots['Site7 / Carr Brick'])
 if(roots['Site7 / Beck Ramp']&&places.BECK?.approach){
  const {views,approach}=places.BECK
  views[4]=approach[0]
  views.push(...approach.slice(1))
 }
 if(roots['Site7 / ABC Sand']){
  for(const k of ['A','B','C'])if(places[k]?.approach)places[k].views.push(...places[k].approach)
  // Use the walking surface on the diagonal garden deck, above the channel.
  roots['Bridge / Garden deck']?.traverse(m=>{if(m.isMesh){gardenDeck.push(m);surfaces.push(m);m.base=m.material}})
 }
 if(roots['Site7 / Rock Pavers']&&places.RBS?.approach){
  places.RBS.views.push(...places.RBS.approach)
 }
 if(roots['Site7 / Lucy Ring']&&places.LSH?.approach){
  places.LSH.views.push(...places.LSH.approach)
 }
 if(roots['Site7 / Tillett Walk']&&places.TILLETT?.approach){
  places.TILLETT.views.push(...places.TILLETT.approach)
 }
 if(roots['Site7 / Carr Brick']&&places.CARR?.approach){
  carr=arcade(renderer,scene,roots.RUL_CARR,surfaces)
  places.CARR.views.push(...places.CARR.approach)
 }
 environment=outdoors(model,places,surfaces)
 for(const [id,v] of Object.entries(places)){
  const button=document.createElement('button')
  button.className='pin'+(v.no?'':' green');button.textContent=v.title;button.dataset.id=id
  button.onclick=()=>visit(id,0,mode==='map')
  $('pins').append(button);markers.push({id,button,p:vec(v.pin)})
 }
 $('bar').value=98;$('msg').textContent='Drawing campus…'
 resize();day();handlers();jump()
 $('update').onclick=()=>location.reload()
 setInterval(async()=>{
  if(document.hidden)return
  try{
   const next=await response('/versions')
   $('update').hidden=(params.has('v')||next[0].id===version)&&next.find(v=>v.id===version)?.revision===edition.revision&&list.length===next.length
  }catch{}
 },12000)
}
$('retry').onclick=()=>location.reload()
init().catch(e=>{console.error(e);$('msg').textContent='Could not open campus. '+e.message;$('retry').hidden=false})
