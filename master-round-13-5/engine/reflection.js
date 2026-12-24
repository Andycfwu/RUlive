import * as T from 'three'
import { Reflector } from 'three/addons/objects/Reflector.js'
// Five local probes. Capture the rendered site once per detailed load, independent
// of the screen frustum. A dark interior term keeps the surrounds readable.
export function probes(studio){
 // Only one extra reflection pass, restricted to the nearest front-facing glass.
 const mirror=studio&&innerWidth>=720?new Reflector(new T.PlaneGeometry(),{textureWidth:720,textureHeight:480,multisample:0}):null
 const projected={value:mirror?.getRenderTarget().texture??null},worldToMirror={value:new T.Matrix4()},depth={value:1e3}
 const axis=new T.Vector3(.920815,0,-.39).normalize()
 const origin=new T.Vector3(-1676.523,-.93,220.472)
 let lastMirror=-Infinity,lastWall
 function reflect(live,scene,renderer,cam){
  if(!mirror)return
  depth.value=1e3
  const dir=cam.getWorldDirection(new T.Vector3()),delta=cam.position.clone().sub(origin)
  if(dir.dot(axis)>-.18||cam.position.y>7||innerWidth<720)return
  const u=-.39*delta.x-.920815*delta.z,v=delta.dot(axis)
  const [center,w]=u<-12&&v<-8?[-15.6,-16.24]:u< -3&&v<-8?[-8,-21.54]:[2,-9.74]
  if(v<w+.15||v>w+26||Math.abs(u-center)>21)return
  if(lastWall===w&&performance.now()-lastMirror<115){depth.value=w;return}
  lastMirror=performance.now();lastWall=w
  mirror.position.copy(origin).addScaledVector(axis,w)
  mirror.quaternion.setFromUnitVectors(new T.Vector3(0,0,1),axis)
  mirror.updateMatrixWorld(true)
  const hidden=[]
  for(const item of live.values())for(const [o] of item.cull||[])if(!o.visible){hidden.push(o);o.visible=true}
  try{
   glass.forEach(o=>o.visible=false)
   mirror.onBeforeRender(renderer,scene,cam)
   worldToMirror.value.copy(mirror.material.uniforms.textureMatrix.value).multiply(mirror.matrixWorld.clone().invert())
   depth.value=w
  }finally{
   glass.forEach(o=>o.visible=true);hidden.forEach(o=>o.visible=false)
   for(const item of live.values())item.drawn=false
  }
 }
 const map=new Map(),glass=[]
 const points={entry:[4.37,-8.76,34.04],court:[-9,-19,33.75],office:[60.9,-42,34.1],lounge:[48,-80,34.4],patio:[-20,-72,33.75]}
 function apply(o,v){
  const name=o.name.split('_')[0], [u,w,h]=points[name]
  const size=innerWidth<720?128:name==='entry'?512:256
  const rt=new T.WebGLCubeRenderTarget(size,{generateMipmaps:true,minFilter:T.LinearMipmapLinearFilter})
  const eye=new T.CubeCamera(.13,3000,rt)
  eye.position.set(-1676.523-.39*u+.920815*w,h-35,220.472-.920815*u-.39*w)
  map.set(name,eye)
  const original=o.material
  o.material=new T.ShaderMaterial({side:T.DoubleSide,uniforms:{projected,worldToMirror,depth,studio:{value:+!!studio},site:{value:rt.texture},probe:{value:eye.position}},
  vertexShader:`varying vec3 P,N;
   void main(){P=(modelMatrix*vec4(position,1.)).xyz; N=mat3(modelMatrix)*normal;
   gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);}`,
  fragmentShader:`uniform sampler2D projected; uniform mat4 worldToMirror; uniform float depth,studio; uniform samplerCube site; uniform vec3 probe; varying vec3 P,N;
   void main(){
    vec3 v=normalize(P-cameraPosition),n=normalize(N);
    vec3 local=P-vec3(-1676.523,0.,220.472);
    float s=dot(local.xz,vec2(n.z,-n.x));
    vec3 ray=reflect(v,n);
    ray.y+=.004*sin(s*4.+cos(local.y*5.));
    float fres=pow(1.-abs(dot(n,v)),3.);
    vec3 shifted=ray+(P-probe)/max(13.,34.-ray.y*26.);
    vec3 sky=textureCube(site,shifted,0.35).rgb;
    float gap=abs(dot(local.xz,vec2(.920815,-.39))-depth);
    if(gap<1.25&&abs(dot(n.xz,vec2(.920815,-.39)))>.99){
     vec4 uv=worldToMirror*vec4(P,1.);
     vec2 coord=uv.xy/uv.w;
     coord.y+=.0018*sin(s*4.+cos(local.y*5.));
     if(uv.w>.01&&all(greaterThan(coord,vec2(0.)))&&all(lessThan(coord,vec2(1.))))
      sky=mix(sky,texture2D(projected,coord).rgb,.81);
    }
    vec3 tint=vec3(.011,.021,.028)+vec3(.018,.012,.006)*smoothstep(.25,.8,cos(3.*s));
    vec3 light=tint+sky*vec3(.75,.93,1.)*(.23+.43*fres);
    light*=.88+.12*smoothstep(-2.4,-1.6,P.y);
    if(studio>.5){
     light*=vec3(.83,.93,.97)*(.88+.12*smoothstep(-2.,1.,P.y));
     light+=sky*.085*fres;
    }
    gl_FragColor=vec4(light,1.);
    #include <colorspace_fragment>
   }`})
  glass.push(o)
  o.castShadow=false
  v.reflection={dispose(){if(mirror){mirror.dispose();mirror.geometry.dispose()}for(const eye of map.values())eye.renderTarget.dispose();original.dispose()}}
 }
 function capture(live,scene,renderer){
  const hidden=[]
  for(const v of live.values())for(const [o] of v.cull||[])if(!o.visible){hidden.push(o);o.visible=true}
  const auto=renderer.shadowMap.autoUpdate
  try{
   glass.forEach(o=>o.visible=false)
   renderer.shadowMap.autoUpdate=false;renderer.shadowMap.needsUpdate=true
   for(const eye of map.values())eye.update(renderer,scene)
  }finally{
   renderer.shadowMap.autoUpdate=auto
   glass.forEach(o=>o.visible=true)
   hidden.forEach(o=>o.visible=false)
   for(const v of live.values())v.drawn=false
  }
 }
 return {apply,capture,reflect}
}
export function surface(o,studio){
 const m=o.material
 if(studio&&m.aoMap)m.aoMapIntensity=.76
 if(studio&&m.name==='brick')m.color.multiplyScalar(1.14)
 if(studio&&m.name==='turf')m.color.setRGB(.87,.89,.88)
 if(/^(spray|shadeleaf|hedge)$/.test(m.name)){
  o.raycast=()=>{}
  m.alphaToCoverage=true
  m.emissiveMap=m.map;m.emissive.setRGB(.18,.195,.15)
 }
 if(['brick','slabs','paver','cement','asphalt','bark','metal','deck','soil','turf'].includes(m.name)){
  if(!m.normalMap)m.bumpMap=m.map;m.bumpScale=({brick:.017,slabs:.006,asphalt:.009,turf:.024,bark:.024,paver:.009})[m.name]||.007
  m.roughness=.91
 }
 if(['bronze','silver','frame','alum','metal','iron'].includes(m.name)){
  m.roughness=.42;m.metalness=.28
 }
 if(o.name.startsWith('surface_')||o.name.startsWith('walk_')||m.name==='brick'||m.name==='cement'||m.name==='metal'){
  m.customProgramCacheKey=()=>m.name+studio
  m.onBeforeCompile=s=>{
   s.uniforms.roadWear={value:m.name==='asphalt'?1:m.name==='roadpaint'||m.name==='stripe'?2:0}
   s.uniforms.brickwork={value:m.name==='brick'?1:0}
   s.vertexShader='varying vec3 local;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nlocal=position-vec3(-1676.523,0.,220.472);')
   s.fragmentShader='uniform float roadWear,brickwork; varying vec3 local;\n'+s.fragmentShader.replace('#include <opaque_fragment>',`
    vec2 p=vec2(dot(local.xz,vec2(-.39,-.920815)),dot(local.xz,vec2(.920815,-.39)));
    float shade=1.;
    if(p.x>-34. && p.x<11. && p.y>-22. && p.y<0.){
      float front=p.x<-18.7?-15.8:p.x<-12.6?-16.45:p.x<-3.?-21.8:p.x<2.?-9.86:-10.78;
      float dy=max(0.,p.y-front);
      float border=length(max(abs(p-vec2(-7.75,-9.37))-vec2(4.74,1.21),vec2(0.)));
      float edge=length(max(abs(p-vec2(-24.4,-11.11))-vec2(7.7,1.25),vec2(0.)));
      float ao=1.-.4*exp(-min(min(border,edge),dy)*2.4);
      float seats=min(length(max(abs(p-vec2(-1.74,-9.27))-vec2(.86,.17),vec2(0.))),length(max(abs(p-vec2(.91,-9.27))-vec2(.86,.17),vec2(0.))));
      shade=mix(1.,ao*(1.-.46*exp(-seats*3.2)),1.-smoothstep(-2.33,-1.46,local.y));
    }
    // Wear follows the bus pull-in and the main roadway. No painted fake routes.
    if(roadWear>.5){
     float dy=p.y+pow(max(0.,p.x-23.),2.)*.0037-.013*pow(max(0.,-p.x-7.),2.);
     float tire=exp(-pow(abs(abs(dy-3.34)-1.03)*2.3,2.))
              +exp(-pow(abs(abs(dy-18.69)-.876)*2.12,2.));
     float fleck=fract(sin(dot(floor(p*140.),vec2(33.43,78.32)))*739.1);
     float chips=mix(.72,1.,smoothstep(.05,.39,fleck));
     shade*=roadWear>1.5?chips:(1.-tire*.147+.062*sin(p.x*.35+cos(p.y*.7)));
    }
    if(brickwork>.5){
     shade*=mix(.59,1.,smoothstep(-2.68,-1.57,local.y));
     shade*=1.-.24*exp(-abs(local.y-1.48)*8.);
    }
    ${studio?'shade=mix(1.,shade,.46);':''}
    #ifdef USE_AOMAP
     float contact=texture2D(aoMap,vAoMapUv).r;
     shade*=mix(.54,1.,contact);
    #endif
    outgoingLight*=shade;
    #include <opaque_fragment>`)
  }
 }
}
