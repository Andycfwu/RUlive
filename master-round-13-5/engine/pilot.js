import {glazing,capture,grain} from './daylight.js'
import * as T from 'three'
import {surface,probes} from './reflection.js'
export function pilot(scene,renderer,light,sky,cam,live){
 const origin=new T.Vector3(-1676.523,-2,220.472)
 const active={value:0}
 const gl=new T.WebGLCubeRenderTarget(256,{generateMipmaps:true,minFilter:T.LinearMipMapLinearFilter})
 const camera=new T.CubeCamera(.15,420,gl)
 camera.position.copy(origin).add(new T.Vector3(-7.97,1.19,1.31))
 const dome=new T.Mesh(new T.SphereGeometry(1500,32,20),new T.ShaderMaterial({side:T.BackSide,depthWrite:false,
 vertexShader:'varying vec3 dir;void main(){dir=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
 fragmentShader:`varying vec3 dir;
 float seed(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.55);}
 float mist(vec2 p){
  vec2 i=floor(p); vec2 t=fract(p);t=t*t*(3.-2.*t);
  return mix(mix(seed(i),seed(i+vec2(1.,0.)),t.x),mix(seed(i+vec2(0.,1.)),seed(i+1.),t.x),t.y);
 }
 void main(){
  vec3 d=normalize(dir);
  vec3 horizon=mix(vec3(.78,.865,.97),vec3(.094,.292,.555),smoothstep(-.068,.55,d.y));
  vec2 a=d.xz/max(d.y,.06)*vec2(.86,2.26)+4.;
  float fog=mist(a)*.51+mist(a*2.2)*.24+mist(a*4.5)*.132+mist(a*8.3)*.079+mist(a*15.2)*.039;
  float wisps=smoothstep(.50,.82,fog)*smoothstep(.039,.23,d.y);
  gl_FragColor=vec4(mix(horizon,vec3(.99,.975,.95),.54*wisps),1.);
 
 #include <colorspace_fragment>
 }`}))
 dome.renderOrder=-1000;dome.frustumCulled=false;scene.add(dome)
 renderer.shadowMap.type=T.PCFShadowMap
 light.shadow.mapSize.setScalar(innerWidth<720?1024:2048)
 Object.assign(light.shadow.camera,{left:-35,right:35,top:35,bottom:-35,near:2,far:180})
 light.shadow.camera.updateProjectionMatrix()
 light.shadow.bias=-.00016;light.shadow.normalBias=.022;light.shadow.radius=2
 let lastRoot,key=''
 const cost={passes:0,calls:0,triangles:0}
 const render=renderer.render.bind(renderer)
 let recording=false
 renderer.render=(...args)=>{
  const result=render(...args)
  if(recording){cost.passes++;cost.calls+=renderer.info.render.calls;cost.triangles+=renderer.info.render.triangles}
  return result
 }
 function prepare(o,row,v){
  if(row.source!=='BSC'){
   const m=o.material,house=row.qa&&row.kind==='building'||row.id==='building:4160'&&row.lod===2
   o.receiveShadow=true
   o.castShadow=!!(house||row.kind==='building'||row.role==='outdoor'||row.role==='landscape'||row.qa)
   if(house&&/glass|glaz/i.test(m.name))glazing(o,v)
   else if(row.qa&&m.name==='spray'){
    m.alphaToCoverage=true;m.emissiveMap=m.map;m.emissive.setRGB(.16,.17,.14)
   }else if((row.kind==='terrain'||row.id.endsWith(':finish'))&&!row.cells.some(c=>['613_750','614_750'].includes(c)))grain(m)
  }
  if(row.source==='BSC'){
   o.castShadow=!o.name.startsWith('walk_');o.receiveShadow=true
   if(!o.castShadow)v.floors.push(o)
   if(o.name.endsWith('_glass')){
    v.probes??=probes(row.studio);v.probes.apply(o,v)
   }else if(o.material.name==='glass'){
    o.material.envMap=gl.texture;o.material.envMapIntensity=2.12
   }else{
    if(row.studio){
     const m=o.material
     m.name=m.name.replace(/^Ground_/,'')
     if(o.name.startsWith('Planting')&&!o.name.endsWith('Twig'))o.raycast=()=>{}
    }
    surface(o,!!row.studio)
   }
  }
  if((row.kind==='terrain'||row.role==='site')&&row.cells.some(k=>k==='614_750'||k==='613_750')){
   o.receiveShadow=true
   if(row.kind!=='terrain'&&!row.id.endsWith(':finish'))return
   const mat=o.material
   mat.onBeforeCompile=s=>{
    s.uniforms.bsc=active
    s.vertexShader='varying vec2 loc;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nloc=(modelMatrix*vec4(position,1.)).xz;')
    s.fragmentShader='varying vec2 loc;uniform float bsc;\n'+s.fragmentShader.replace('#include <clipping_planes_fragment>',`#include <clipping_planes_fragment>
    if(bsc>.5){
     vec2 d=loc-vec2(-1676.523,220.472);
     float x=dot(d,vec2(-.39,-.920815)),y=dot(d,vec2(.920815,-.39));
     if((x>-3.02&&x<7.12&&y<-9.6&&y>-11.15)||(x>-18.71&&x<-3.01&&y<-10.5&&y>-15.81)||(x>-12.34&&x<-3.12&&y<-15.65&&y>-21.6)||(x>-16.245&&x<-12.535&&y<-8.206&&y>-10.63)) discard;
    }`)
   }
  }
 }
 function update(ready,selected,mode,study){
  for(const k in cost)cost[k]=0
  recording=true
  try{illuminate(ready,selected,mode,study)}finally{recording=false}
 }
 function illuminate(ready,selected,mode,study){
  const obj=live.get('building:3834'),root=obj?.row.source==='BSC'?obj.root:null
  const on=!!root
  if(lastRoot!==root){
   active.value=on?1:0;dome.visible=on
   renderer.shadowMap.enabled=light.castShadow=on
   light.target.position.copy(on?origin:new T.Vector3())
   light.position.copy(on?origin.clone().add(new T.Vector3(39,54,-50)):new T.Vector3(0,1,0))
   light.intensity=on?2.23:2;sky.intensity=on?1.42:1.7
   Object.assign(light.shadow.camera,{left:-35,right:35,top:35,bottom:-35,far:180})
   light.shadow.camera.updateProjectionMatrix()
   light.shadow.bias=-.00016;light.shadow.normalBias=.022
   lastRoot=root;key=''
  }
  renderer.shadowMap.autoUpdate=!on||!ready||!obj?.probes
  if(!on){
   const center=live.get('building:'+selected)
   const active=!!center&&['3133','6290','8320','4160'].includes(selected)
   dome.visible=active;dome.position.copy(cam.position)
   renderer.shadowMap.enabled=light.castShadow=active&&mode!=='plan'
   if(!active){
    light.position.set(0,1,0);light.target.position.set(0,0,0);light.intensity=2;sky.intensity=1.7
    return
   }
   const c=mode==='eye'?cam.position.clone():center.box.getCenter(new T.Vector3())
   const s=light.shadow.camera,r=mode==='eye'?36:100
   if(s.right!==r||light.target.position.distanceTo(c)>12){
    Object.assign(s,{left:-r,right:r,top:r,bottom:-r,far:410});s.updateProjectionMatrix()
    light.target.position.copy(c);light.position.copy(c).add(new T.Vector3(96,119,-86))
   }
   light.intensity=3.08;sky.intensity=1.28
   light.shadow.normalBias=.015;light.shadow.bias=-.00005
   if(ready&&mode!=='plan')capture(center,scene,renderer,live,cam)
   return
  }
  dome.position.copy(cam.position)
  if(obj.probes){
   // Keep the local light frustum centred near the current pedestrian.
   let center=cam.position.clone();center.y=origin.y
   if(cam.position.y>45)center.copy(origin).add(new T.Vector3(-54,0,13))
   const r=cam.position.y>45?116:cam.position.y>10?58:34
   const shadow=light.shadow.camera
   if(key!==root.uuid||light.target.position.distanceTo(center)>13||shadow.right!==r){
    renderer.shadowMap.needsUpdate=true
    Object.assign(shadow,{left:-r,right:r,top:r,bottom:-r,far:410})
    shadow.updateProjectionMatrix()
    light.position.copy(center).add(new T.Vector3(96,119,-86))
    light.target.position.copy(center)
    light.intensity=3.26;sky.intensity=1.16
    light.shadow.normalBias=.014;light.shadow.bias=-.000048
   }
   if(ready&&key!==root.uuid){renderer.shadowMap.needsUpdate=true;obj.probes.capture(live,scene,renderer);key=root.uuid}
   if(ready)obj.probes.reflect(live,scene,renderer,cam)
  }else if(key!==root.uuid&&live.size>3){
   const glass=[]
   root.traverse(o=>{if(o.material?.name==='glass'){glass.push(o);o.visible=false}})
   try{camera.update(renderer,scene)}finally{for(const o of glass)o.visible=true}
   key=root.uuid
  }
 }
 return {prepare,update,stats:()=>({...cost})}
}
