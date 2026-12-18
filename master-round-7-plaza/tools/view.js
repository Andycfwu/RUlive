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
const views={...FOCUS,
 east:['East campus',[163,308,598],[162,0,396],47,'All ten buildings use the handoff geometry. Explore the green and plaza.'],
 carr:['Carr Library',[7,61,385],[69,-1,322],43,'The southwest bank drops more than 4 m from the high side. Check the outside edge of the footprint.'],
 lucy:['Lucy Stone',[118,168,526],[267,1,402],49,'The full south wing and east return now have ground coverage. Underpasses and thresholds remain provisional.'],
 site:['Whole site',[73,470,795],[0,1,254],45,'Compare with the earlier Round 7 site. The bridge study can be toggled separately.'],
 bridge:['Bridge study',[9,8,220],[38,4,235],53,'Toggle the study to inspect the two closed walls. Check beam edges, post feet and both red headers on site.'],
 recess:['Tillett recess',[258,4,433],[244,4,420],60,'From the small circle looking northwest. The back of this recess is unresolved.'],
 arcade:['Carr arcade',[106,6,278],[84,3,303],52,'Photograph both landing ends and the pavement joint by the lawn.'],
 dining:['Dining Commons',[83,32,299],[12,4,266],47,'Dining and Club use provisional levels. The bridge study is optional.'],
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
 ['entry','Dining doors','4176-dining','Brick replaces the lawn at the Dining doors. The sign is on the projecting canopy.'],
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
let model,oldGround,changed=[],current='bowl',moving=false,frame
scene.background=new T.Color(0xdce9f1)
scene.fog=new T.Fog(0xe0e9ec,460,1900)
scene.add(new T.HemisphereLight(0xe7f0ff,0xf9ebe1,1.63))
const sun=new T.DirectionalLight(0xfff5df,2.12)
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
function clearPick(){marker.visible=false;$('meter').textContent='Tap a site surface for elevation'}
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
const LAMPS=[[20.60000000000582, 4.180779999999999, 219.79999999998836, 1], [20.10000000000582, 4.178709999999995, 208.29999999998836, 1], [25.70000000001164, 4.840449999999997, 184.60000000000582, 1], [38.29999999998836, 5.349219999999995, 167.5, 1], [51.0, 5.921099999999996, 150.0, 1], [-5.399999999994179, 5.476469999999999, 178.39999999999418, 1], [-22.10000000000582, 5.782089999999997, 166.0, 1], [-37.29999999998836, 6.00403, 154.89999999999418, 1], [-53.70000000001164, 6.267649999999996, 143.5, 1], [-10.5, 4.573159999999994, 226.70000000001164, 1], [-25.60000000000582, 4.75244, 229.60000000000582, 1], [-43.5, 4.920379999999994, 233.0, 1], [0.5, 4.309639999999995, 227.5, 1], [-10.799999999988358, 4.214299999999994, 243.0, 1], [-29.79999999998836, 4.059989999999999, 248.70000000001164, 1], [49.70000000001164, 4.127969999999998, 234.5, 1], [60.0, 3.6359999999999957, 247.0, 1], [36.5, 4.335859999999997, 274.29999999998836, 1], [17.28876495361328, 7.205199956893921, -13.75731086730957, 0], [18.801965713500977, 7.205199956893921, -12.641679763793945, 0], [33.38663959503174, 7.366260051727295, -1.8889293670654297, 0], [34.899840354919434, 7.366260051727295, -0.7733058929443359, 0], [45.29907011985779, 7.661890029907227, 6.893667221069336, 0], [46.81226992607117, 7.661890029907227, 8.009294509887695, 0], [65.58239030838013, 8.322119951248169, 21.84782314300537, 0], [67.0955901145935, 8.322119951248169, 22.963449478149414, 0], [81.68027019500732, 8.810670137405396, 33.71619892120361, 0], [83.1934700012207, 8.810670137405396, 34.83182883262634, 0], [97.77814674377441, 9.187939882278442, 45.58457887172699, 0], [99.29134559631348, 9.187939882278442, 46.70020389556885, 0], [115.48580932617188, 9.380130052566528, 58.63979387283325, 0], [116.99900817871094, 9.380130052566528, 59.75541877746582, 0], [133.99836349487305, 9.454879999160767, 72.2884292602539, 0], [135.51156616210938, 9.454879999160767, 73.40405368804932, 0], [150.9011344909668, 9.532789945602417, 84.75022315979004, 0], [152.41433334350586, 9.532789945602417, 85.86585426330566, 0], [167.80390548706055, 9.637870073318481, 97.2120189666748, 0], [169.3171043395996, 9.637870073318481, 98.32765007019043, 0], [184.7066764831543, 9.744270086288452, 109.67382049560547, 0], [186.21987533569336, 9.744270086288452, 110.78944396972656, 0], [201.60943984985352, 9.863790035247803, 122.13561248779297, 0], [203.1226463317871, 9.863790035247803, 123.2512435913086, 0], [-71.96295547485352, 8.747720003128052, 63.21724891662598, 0], [-70.84732818603516, 8.747720003128052, 61.70404815673828, 0], [-58.3143196105957, 8.272770047187805, 44.70468890666962, 0], [-57.198692321777344, 8.272770047187805, 43.191488893702626, 0], [-45.25910568237305, 7.757680058479309, 26.997023582458496, 0], [-44.14347839355469, 7.757680058479309, 25.483824729919434, 0], [-32.203887939453125, 7.321500062942505, 9.289363861083984, 0], [-31.0882568359375, 7.321500062942505, 7.776163101196289, 0], [-20.928932189941406, 7.1905200481414795, -6.003622055053711, 0], [-19.81330108642578, 7.1905200481414795, -7.516820907592773, 0], [-4.511989593505859, 7.078920006752014, -29.855060577392578, 0], [-2.998790740966797, 7.078920006752014, -28.739429473876953, 0], [-50.98210144042969, 6.055020034313202, 70.06340885162354, 0], [-36.74005126953125, 5.487040013074875, 50.74595880508423, 0], [-18.344066619873047, 4.801410034298897, 25.794248580932617, 0], [-6.475688934326172, 4.436560019850731, 9.696372985839844, 0], [-99.11246871948242, 4.955310032237321, 49.487443923950195, 0], [-88.43092727661133, 4.648930039256811, 34.999353647232056, 0], [-79.52964401245117, 4.664440035820007, 22.925949096679688, 0], [-71.81520080566406, 4.701340034604073, 12.462328910827637, 0], [-62.320499420166016, 4.7319100350141525, -0.4159717559814453, 0], [-54.012630462646484, 4.700970036908984, -11.684486389160156, 0], [-44.51792907714844, 4.692960027605295, -24.562786102294922, 0], [-35.023231506347656, 4.701850030571222, -37.44108581542969, 0], [-65.57498931884766, 4.738510031253099, 31.971808910369873, 0], [-57.26712417602539, 4.722110033035278, 20.703293800354004, 0], [-47.17900466918945, 4.630910038948059, 7.020097732543945, 0], [-37.09088134765625, 4.444140046834946, -6.663095474243164, 0], [-27.002761840820312, 4.445150047540665, -20.34629249572754, 0], [-16.914642333984375, 4.569410033524036, -34.02948760986328, 0], [111.61283874511719, 6.132410049438477, 34.63874888420105, 0], [122.29438018798828, 6.088100016117096, 20.150659561157227, 0], [133.56933975219727, 6.088280022144318, 4.85767936706543, 0], [143.0640411376953, 6.0218300223350525, -8.020620346069336, 0], [131.815673828125, 6.825520038604736, 49.53356385231018, 0], [142.4972152709961, 6.192840039730072, 35.0454740524292, 0], [153.77217483520508, 6.104340016841888, 19.752493858337402, 0], [163.2668800354004, 6.069720029830933, 6.87419319152832, 0]];
// Illustrative evening preview. Use five nearby lights and inexpensive distant glow.
const halo=document.createElement('canvas')
halo.width=halo.height=96
const ctx=halo.getContext('2d'),grad=ctx.createRadialGradient(48,48,0,48,48,48)
for(const [u,alpha] of [[0,1],[.08,.89],[.25,.25],[.6,.055],[1,0]])grad.addColorStop(u,'rgba(255,217,147,'+alpha+')')
ctx.fillStyle=grad;ctx.fillRect(0,0,96,96)
const glow=new T.SpriteMaterial({map:new T.CanvasTexture(halo),transparent:true,blending:T.AdditiveBlending,depthWrite:false})
const points=LAMPS.map(([x,y,z,fresh])=>{
 const node=new T.Sprite(glow)
 node.position.set(x,y,z);node.scale.setScalar(2.8)
 node.visible=false;scene.add(node)
 return {node,fresh}
})
const bulbs=Array.from({length:5},()=>{const l=new T.PointLight(0xffd294,58,13,2);scene.add(l);l.visible=false;return l})
const ambient=scene.children.find(o=>o.isHemisphereLight)
let dusk=false
function illuminate(){
 const nearby=[]
 for(const pt of points){
  pt.node.visible=dusk&&(!pt.fresh||!oldGround.visible)
  if(pt.node.visible)nearby.push(pt.node.position)
 }
 const anchor=camera.position.clone().lerp(controls.target,.39)
 nearby.sort((a,b)=>a.distanceToSquared(anchor)-b.distanceToSquared(anchor))
 for(const [i,b] of bulbs.entries()){
  b.visible=dusk&&i<nearby.length
  if(b.visible){b.position.copy(nearby[i]);b.position.y-=.27}
 }
}
$('dusk').onclick=()=>{
 dusk=!dusk;$('dusk').setAttribute('aria-pressed',String(dusk))
 sun.intensity=dusk?.13:2.12;ambient.intensity=dusk?.56:1.63
 ambient.color.setHex(dusk?0x99b6fc:0xe7f0ff);ambient.groundColor.setHex(dusk?0x82778b:0xf9ebe1)
 scene.background.setHex(dusk?0x4b638a:0xdce9f1);scene.fog.color.setHex(dusk?0x425777:0xe0e9ec)
 draw()
}

function draw(){
 if(!model||frame)return
 frame=requestAnimationFrame(()=>{frame=0;illuminate();r.render(scene,camera);positionLabels();canvas.dataset.camera=current;canvas.dataset.expanded=String(!oldGround.visible)})
}
function resize(){
 r.setPixelRatio(Math.min(devicePixelRatio,moving?.78:1.55))
 r.setSize(innerWidth,innerHeight,false);camera.aspect=innerWidth/innerHeight;camera.updateProjectionMatrix();draw()
}
function view(key){
 if(!Object.hasOwn(views,key))key='bowl'
 clearPick();current=key
 const [name,eye,goal,fov,info]=views[key]
 camera.position.fromArray(eye);controls.target.fromArray(goal)
 const radius=FOCUS[key]?44:410
 sun.target.position.fromArray(goal);sun.position.set(-36,70,46).multiplyScalar(6).add(sun.target.position)
 Object.assign(sun.shadow.camera,{left:-radius,right:radius,top:radius,bottom:-radius})
 sun.shadow.normalBias=FOCUS[key]?.012:.055;sun.shadow.bias=FOCUS[key]?-.000009:-.00021
 sun.shadow.camera.updateProjectionMatrix();sun.shadow.needsUpdate=true
 if(innerWidth<650){
  if(FOCUS[key])camera.position.sub(controls.target).multiplyScalar(1.32).add(controls.target)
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
function parse(b64){return new GLTFLoader().parseAsync(Uint8Array.from(atob(b64),x=>x.charCodeAt(0)).buffer,'')}
async function init(){
 const [a,b,study]=await Promise.all([parse(NEW),parse(OLD),parse(BRIDGE)])
 scene.add(study.scene);study.scene.visible=false
 $('bridge').onclick=()=>{
  study.scene.visible=!study.scene.visible
  $('bridge').setAttribute('aria-pressed',String(study.scene.visible))
  sun.shadow.needsUpdate=true;draw()
 }
 model=a.scene;oldGround=b.scene
 scene.add(model,oldGround)
 changed=model.children.filter(n=>DIFF.includes(n.userData.name))
 if(changed.length!==DIFF.length)throw Error('Layer names '+changed.length)
 batchFacades(model)
 for(const layer of [model,oldGround,study.scene])layer.traverse(n=>{
  if(!n.isMesh)return
  n.receiveShadow=true
  n.castShadow=!/^(Terrain|Streets|Paths)/.test(n.userData.name||n.name)
  if(n.material.transmission)n.material.transmission=0
  if(n.material.map)n.material.map.anisotropy=Math.min(4,r.capabilities.getMaxAnisotropy())
  if(n.material.name==='Paint'){n.material.polygonOffset=true;n.material.polygonOffsetFactor=-1;n.material.polygonOffsetUnits=-2}
  if((n.userData.name||'').startsWith('Trees review'))n.visible=false
 })
 for(const [prior,group] of [[false,changed],[true,oldGround.children]])for(const node of group)node.traverse(o=>{
  if(o.isMesh&&!/Seating|Furnishings|Commons .+Planting|Lights|Shelter|Outdoor cafe/.test(o.userData.name)){o.prior=prior;o.base=o.material;pickable.push(o)}
 })
// Local world-space texture variation for both before and after views.
function terrainFinish(sceneRoot){
 const seen=new Set()
 sceneRoot.traverse(node=>{
 if(!node.isMesh||seen.has(node.material))return
 const m=node.material,grass=['Lawn','Turf','Meadow'].includes(m.name)
 if(!grass&&m.name!=='Plaza_Masonry')return
 seen.add(m)
 if(grass)m.color.setHex(0x839757)
 m.onBeforeCompile=shader=>{
 shader.vertexShader='varying vec3 vSite;\n'+shader.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nvSite=(modelMatrix * vec4(position,1.)).xyz;')
 shader.fragmentShader=`
 varying vec3 vSite;
 float rnd(vec2 p){vec3 q=fract(p.xyx*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
 float noise7(vec2 p){
 vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f);
 return mix(mix(rnd(i),rnd(i+vec2(1,0)),f.x),mix(rnd(i+vec2(0,1)),rnd(i+vec2(1)),f.x),f.y);}
 `+shader.fragmentShader.replace('#include <color_fragment>',`#include <color_fragment>
 vec2 st=vSite.xz+vSite.y*vec2(.23,.77);
 float grain=noise7(st*165.)-.5, small=noise7(st*22.)-.5;
 float band=noise7(st*.82)-.5;
 `+(grass?`
 float tuft=noise7(st*vec2(110.,44.))-.5;
 float mask7=1.-smoothstep(.02,.20,length(fwidth(st)));
 diffuseColor.rgb*=1.+band*.20+small*.18+mask7*(tuft*.41+grain*.3)+.14*(noise7(st*.15)-.5);
 `:`diffuseColor.rgb*=1.+band*.12+small*.13+grain*.24;`))
 }
 m.customProgramCacheKey=()=>grass?'turf7':'stone7'
 })
}
terrainFinish(model);terrainFinish(oldGround)

 setupGuide(4147,'carr',[69,.4,322]);setupGuide(4153,'lucy',[278,2,385])
 layers();campusLight(model)(true)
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
