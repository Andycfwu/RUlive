import * as T from 'three'
// One local cube per active center. No mirror pass on the new buildings.
// Hide the panes during capture and sample the local map directly, avoiding
// repeated six-face refreshes during camera rotation or reflection recursion.
export function glazing(o,v){
 const old=o.material
 if(!v.panes){
  v.panes=[]
  const rt=new T.WebGLCubeRenderTarget(innerWidth<720?128:256,{generateMipmaps:true,minFilter:T.LinearMipmapLinearFilter})
  v.eye=new T.CubeCamera(.18,3000,rt)
  const prior=v.reflection,removed=new Set()
  v.removed=removed
  v.reflection={dispose(){prior?.dispose();rt.dispose();for(const m of removed)m.dispose()}}
 }
 v.panes.push(o);v.removed.add(old)
 o.castShadow=false
 o.material=new T.ShaderMaterial({side:T.DoubleSide,name:'Local glass',
 uniforms:{capture:{value:v.eye.renderTarget.texture},origin:{value:v.eye.position}},
 vertexShader:`varying vec3 P,N;
 void main(){P=(modelMatrix*vec4(position,1.)).xyz;N=mat3(modelMatrix)*normal;gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);}`,
 fragmentShader:`varying vec3 P,N;uniform vec3 origin;uniform samplerCube capture;
 void main(){
  vec3 n=normalize(N),v=normalize(P-cameraPosition);
  float f=pow(1.-clamp(abs(dot(v,n)),0.,1.),3.);
  vec3 r=reflect(v,n);vec3 offset=P-origin;
  r+=offset/max(28.,length(offset)*2.4);
  r.y+=.002*sin(dot(offset.xz,vec2(n.z,-n.x))*4.+cos(4.*P.y));
  vec3 local=textureCube(capture,r,.32).rgb;
  vec3 tint=vec3(.013,.023,.03);
  gl_FragColor=vec4(tint+local*vec3(.79,.93,1.)*(.29+.43*f),1.);
  #include <colorspace_fragment>
 }`})
}
export function capture(v,scene,renderer,live,cam){
 if(!v?.panes||v.captured&&cam.position.distanceTo(v.eye.position)<32)return
 const hidden=[]
 for(const item of live.values())for(const [o] of item.cull||[])if(!o.visible){hidden.push(o);o.visible=true}
 const auto=renderer.shadowMap.autoUpdate
 try{
  v.eye.position.copy(cam.position)
  renderer.shadowMap.autoUpdate=false;renderer.shadowMap.needsUpdate=true
  for(const o of v.panes)o.visible=false
  v.eye.update(renderer,scene);v.captured=true
 }finally{
  for(const o of v.panes)o.visible=true
  for(const o of hidden)o.visible=false
  for(const item of live.values())item.drawn=false
  renderer.shadowMap.autoUpdate=auto
 }
}
// Modulate vertex-colored lawns, walks and asphalt in metres, keeping
// existing finish boundaries, textured faces and linework intact.
export function grain(m){
 if(m.map||!m.isMeshStandardMaterial||m.userData.grain)return
 m.userData.grain=true
 m.customProgramCacheKey=()=> 'campus-grain'
 m.onBeforeCompile=s=>{
  s.vertexShader='varying vec3 pSite;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\npSite=(modelMatrix*vec4(position,1.)).xyz;')
  s.fragmentShader=`varying vec3 pSite;
   float randSite(vec2 p){vec3 a=fract(p.xyx*.1031);a+=dot(a,a.yzx+33.33);return fract((a.x+a.y)*a.z);}
   float noiseSite(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
    return mix(mix(randSite(i),randSite(i+vec2(1,0)),f.x),mix(randSite(i+vec2(0,1)),randSite(i+1.),f.x),f.y);}
   `+s.fragmentShader.replace('#include <color_fragment>',`#include <color_fragment>
    vec2 x=pSite.xz;
    float closeUp=1.-smoothstep(12.,48.,length(cameraPosition-pSite));
    float n=noiseSite(x*.43)-.5,m=noiseSite(x*3.5)-.5,w=randSite(floor(x*85.))-.5;
    bool lawn=diffuseColor.g>max(diffuseColor.r*1.035,diffuseColor.b*1.2);
    if(lawn)diffuseColor.rgb*=vec3(.63,.70,.48)*(1.+.29*n+.18*m+closeUp*.4*w);
    else diffuseColor.rgb*=.92+.08*n+.07*m+closeUp*.17*w;
   `)
 }
}
