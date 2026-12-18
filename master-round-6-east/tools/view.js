import * as T from 'three'
import {Line2} from 'three/addons/lines/Line2.js'
import {LineGeometry} from 'three/addons/lines/LineGeometry.js'
import {LineMaterial} from 'three/addons/lines/LineMaterial.js'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'
import {campusLight,batchFacades} from '../../master-round-5/review/campus.js'
const $=id=>document.getElementById(id)
const canvas=$('canvas'),r=new T.WebGLRenderer({canvas,antialias:true,powerPreference:'high-performance'})
const scene=new T.Scene(),camera=new T.PerspectiveCamera(42,1,.14,2400),controls=new OrbitControls(camera,canvas)
const views={
 east:['East campus',[163,308,598],[162,0,396],47,'Toggle Drafts to preview both buildings. Compare the terrain south and east of Lucy Stone with Previous fit.'],
 carr:['Carr Library',[7,61,385],[69,-1,322],43,'The southwest bank drops more than 4 m from the high side. Check the outside edge of the footprint.'],
 lucy:['Lucy Stone',[118,168,526],[267,1,402],49,'The full south wing and east return now have ground coverage. Underpasses and thresholds remain provisional.'],
 site:['Whole site',[73,470,795],[0,1,254],45,'Compare with the previous four-building terrain fit. The two outlines are viewer guides.'],
 dining:['Dining Commons',[83,32,299],[12,4,266],47,'Dining and Club use provisional levels. The bridge study is excluded.'],
 beck:['Beck Hall',[-56,30,233],[-104,5,284],50,'The upper walk meets the stone landing. The lower notch remains closed.'],
 tillett:['Tillett Hall',[100,52,333],[197,8,409],42,'Ground follows the slope. Door and loading locations remain open.'],
 business:['Business School',[-145,43,325],[-217,10,248],46,'Road edges and angled support seats are provisional.'],
}
Object.assign(views,{
 bank:['Carr · lower bank',[41,10,362],[62,-2,341],52,'Look along the southwest base. The interpolated ground inside the outline is hidden once a building is added.'],
 court:['Lucy Stone · court',[219,39,438],[266,1,372],54,'Two paths face the circular court. Road and paving limits are approximate.'],
 neck:['Lucy Stone · Quads end',[337,46,537],[285,1,482],44,'The added ground extends beyond the narrow link to the Quads. Confirm post locations on site.']
})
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
let model,oldGround,changed=[],current='east',moving=false,frame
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
const guides=new T.Group(),pickable=[],labels=[],pointer=new T.Raycaster()
const marker=new T.Mesh(new T.SphereGeometry(.28,16,12),new T.MeshBasicMaterial({color:0xe32043,depthTest:false}))
marker.visible=false;marker.renderOrder=20;scene.add(marker,guides)
const relief=new T.ShaderMaterial({
 vertexShader:'varying float h; void main(){vec4 w=modelMatrix * vec4(position,1.);h=w.y+35.;gl_Position=projectionMatrix*viewMatrix*w;}',
 fragmentShader:`varying float h;
 void main(){
 float f=clamp((h-31.)/7.,0.,1.)*3.;
 vec3 low=mix(vec3(.018,.074,.195),vec3(.10,.423,.423),clamp(f,0.,1.));
 vec3 hue=mix(mix(low,vec3(.84,.716,.266),clamp(f-1.,0.,1.)),vec3(.48,.13,.056),clamp(f-2.,0.,1.));
 float a=max(.001,fwidth(h*2.));float line=1.-smoothstep(0.,a,abs(fract(h*2.+.5)-.5));
 gl_FragColor=vec4(mix(hue,hue*.3,line*.75*(1.-smoothstep(.22,.7,a))),1.);
 #include <colorspace_fragment>
 }`})
function setupGuide(key,id,pos){
 const vertices=OUTLINES[key].map(([x,y,z])=>[x,y+.09,z])
 vertices.push(vertices[0])
 for(const [color,width,order] of [[0x192d43,5,10],[0xfff3ab,2.6,11]]){
  const line=new Line2(new LineGeometry().setPositions(vertices.flat()),new LineMaterial({color,linewidth:width,depthTest:false,depthWrite:false,transparent:true}))
  line.renderOrder=order;guides.add(line)
 }
 labels.push([$(id+'-label'),new T.Vector3(...pos)])
}
function positionLabels(){
 for(const [tag,pos] of labels){
  const p=pos.clone().project(camera)
  tag.hidden=!guides.visible||Math.abs(p.x)>.84||Math.abs(p.y)>.72||Math.abs(p.z)>1
  tag.style.left=(p.x+1)*50+'%';tag.style.top=(1-p.y)*50+'%'
 }
}
function clearPick(){marker.visible=false;$('meter').textContent='Tap terrain for modeled elevation'}
function layers(){
 guides.visible=$('bounds').getAttribute('aria-pressed')==='true'
 const on=$('relief').getAttribute('aria-pressed')==='true'
 $('scale').hidden=!on
 for(const o of pickable)o.material=on?relief:o.base
 draw()
}
for(const id of ['bounds','relief'])$(id).onclick=()=>{$(id).setAttribute('aria-pressed',String($(id).getAttribute('aria-pressed')!=='true'));layers()}
let down
canvas.addEventListener('pointerdown',e=>down=[e.clientX,e.clientY])
canvas.addEventListener('pointerup',e=>{
 if(!model||!down||Math.hypot(e.clientX-down[0],e.clientY-down[1])>4)return
 pointer.setFromCamera({x:2*e.clientX/innerWidth-1,y:1-2*e.clientY/innerHeight},camera)
 const hit=pointer.intersectObjects(pickable.filter(n=>n.prior===oldGround.visible),false)[0]
 if(!hit){clearPick();$('meter').textContent='Outside the selected terrain layer';draw();return}
 const p=hit.point
 marker.position.copy(p);marker.scale.setScalar(Math.max(.3,hit.distance/80));marker.visible=true
 const inside=Object.values(OUTLINES).some(loop=>{
  let yes=false
  for(let i=0,j=loop.length-1;i<loop.length;j=i++){
   const [x0,,z0]=loop[i],[x1,,z1]=loop[j]
   if((z0>p.z)!==(z1>p.z)&&p.x<(x1-x0)*(p.z-z0)/(z1-z0)+x0)yes=!yes
  }
  return yes
 })
 $('meter').textContent=(inside?'Inside footprint · estimated ground · ':'')+(35+p.y).toFixed(2)+' m NAVD88 · E '+(155235+p.x).toFixed(1)+' · N '+(187849-p.z).toFixed(1)
 draw()
})
function draw(){
 if(!model||frame)return
 frame=requestAnimationFrame(()=>{frame=0;r.render(scene,camera);positionLabels();canvas.dataset.camera=current;canvas.dataset.expanded=String(!oldGround.visible)})
}
function resize(){
 r.setPixelRatio(Math.min(devicePixelRatio,moving?.78:1.55))
 r.setSize(innerWidth,innerHeight,false);camera.aspect=innerWidth/innerHeight;camera.updateProjectionMatrix();draw()
}
function view(key){
 if(!views[key])key='east'
 clearPick();current=key
 const [name,eye,goal,fov,info]=views[key]
 camera.position.fromArray(eye);controls.target.fromArray(goal)
 if(innerWidth<650){
  if(key==='east'){camera.position.set(420,375,560);controls.target.set(197,0,400)}
  if(key==='lucy'){camera.position.set(264,173,526);controls.target.set(264,1,400)}
  if(key==='carr')camera.position.set(-20,92,415)
 }
 camera.fov=innerWidth<650?Math.min(fov+19,84):fov
 camera.updateProjectionMatrix();controls.update()
 $('info').textContent=info;$('pick').value=key
 for(const b of $('rail').children)b.setAttribute('aria-pressed',String(b.dataset.key===key))
 history.replaceState(null,'','#'+key)
 draw()
}
function expanded(on){
 for(const n of changed)n.visible=on
 oldGround.visible=!on;clearPick()
 for(const k of ['before','after'])$(k).setAttribute('aria-pressed',String(on===(k==='after')))
 sun.shadow.needsUpdate=true;draw()
}
// Building previews are explicitly loaded by the user and discarded on reload.
const drafts=new Map()
function removeDraft(id){
 const draft=drafts.get(id)
 if(!draft)return
 scene.remove(draft.root);draft.button.remove();drafts.delete(id)
 draft.root.traverse(o=>{
  if(o.isMesh){
   o.geometry.dispose()
   for(const tex of Object.values(o.material))if(tex?.isTexture)tex.dispose()
   o.material.dispose()
  }
 })
 $('loaded').hidden=!drafts.size;$('drafts').setAttribute('aria-pressed',String(drafts.size>0))
 sun.shadow.needsUpdate=true;clearPick();draw()
}
async function addFile(file,focus=true){
 const manager=new T.LoadingManager().setURLModifier(url=>{
  if(!url.startsWith('blob:')&&!url.startsWith('data:'))throw Error('Select a self-contained GLB.')
  return url
 })
 const {scene:root}=await new GLTFLoader(manager).parseAsync(await file.arrayBuffer(),'')
 const child=root.children[0],id=child?.userData.name||child?.name
 child?.updateMatrix()
 if(root.children.length!==1||!['RUL_CARR','RUL_LSH'].includes(id)||!child.matrix.equals(new T.Matrix4()))
  throw Error('Use the single-root Carr or Lucy Stone model.glb at identity.')
 const key=id==='RUL_CARR'?'carr':'lucy'
 removeDraft(id)
 root.traverse(o=>{if(o.isMesh){o.receiveShadow=true;o.castShadow=true}})
 const button=document.createElement('button')
 button.textContent=views[key][0]+' ×';button.title='Remove '+file.name;button.onclick=()=>removeDraft(id)
 drafts.set(id,{root,button});$('loaded').append(button);$('loaded').hidden=false;$('drafts').setAttribute('aria-pressed','true')
 scene.add(root);sun.shadow.needsUpdate=true;if(focus)view(key)
 $('meter').textContent='Local preview · '+views[key][0]+' · tap ground to measure'
}
$('drafts').onclick=async()=>{
 const toggle=$('drafts')
 toggle.disabled=true
 try{
  if(drafts.size){
   for(const id of [...drafts.keys()])removeDraft(id)
   $('bounds').setAttribute('aria-pressed','true')
  }else{
   for(const encoded of DRAFTS)await addFile(new File([Uint8Array.from(atob(encoded),ch=>ch.charCodeAt(0))],'Round 1 draft'),false)
   $('bounds').setAttribute('aria-pressed','false')
   $('meter').textContent='Round 1 drafts · trial contacts'
  }
  layers()
 }catch(err){$('meter').textContent=err.message.slice(0,120)}
 finally{toggle.disabled=false}
}
$('add').onclick=()=>$('files').click()
$('files').onchange=async e=>{
 const files=Array.from(e.target.files);e.target.value=''
 for(const file of files)try{await addFile(file)}catch(err){$('meter').textContent=err.message.slice(0,125)}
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
 for(const [prior,group] of [[false,changed],[true,oldGround.children]])for(const node of group)node.traverse(o=>{
  if(o.isMesh){o.prior=prior;o.base=o.material;pickable.push(o)}
 })
 setupGuide(4147,'carr',[69,.4,322]);setupGuide(4153,'lucy',[278,2,385])
 campusLight(model)(true)
 for(const [i,key] of keys.entries()){
  $('pick').append(new Option(views[key][0],key))
  if(i<4){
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
