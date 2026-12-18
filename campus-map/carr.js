import * as T from 'three'

// Only this release removes the terrain underneath the entrance. Use the
// actual finished slabs and sill for walking and for the elevation overlay.
export function arcade(renderer,scene,root,surfaces){
 const panes=[]
 for(const name of ['Flags','Threshold','Fixed','Bank','FarInfill_Estimate']){
  const part=root.getObjectByName('RUL_CARR_F006_'+name)
  part?.traverse(m=>{
   if(!m.isMesh)return
   if(name==='Flags'||name==='Threshold'){
    if(name==='Flags')m.material=slate(m.material)
    surfaces.push(m);m.base=m.material
   }else if(['RUL_CARR_Vision','RUL_CARR_DoorPane'].includes(m.material.name)){
    panes.push([m,m.material])
   }
  })
 }
 if(!panes.length)return
 // Reflect the actual campus in the single recessed northeast glass plane.
 // Share a small buffer across all leaves. Keep the GLB materials at distance.
 const n=new T.Vector3(.59036187,0,-.80713869).normalize()
 const center=new T.Vector3(79.6423,2.5,307.532)
 const plane=new T.Plane().setFromNormalAndCoplanarPoint(n,center)
 const target=new T.WebGLRenderTarget(864,576)
 const eye=new T.PerspectiveCamera(),projection=new T.Matrix4(),frustum=new T.Frustum()
 const bounds=new T.Box3()
 for(const [m] of panes)bounds.expandByObject(m)
 const glass=new T.ShaderMaterial({
  uniforms:{picture:{value:target.texture},project:{value:projection},dark:{value:0}},
  vertexShader:`uniform mat4 project;
   varying vec4 screen;
   varying vec3 look;
   void main(){
    vec4 p=modelMatrix*vec4(position,1.);
    look=cameraPosition-p.xyz;
    screen=project*p;
    gl_Position=projectionMatrix*viewMatrix*p;
   }`,
  fragmentShader:`uniform sampler2D picture;
   uniform float dark;
   varying vec4 screen;
   varying vec3 look;
   void main(){
    vec2 uv=.5+.5*screen.xy/screen.w;
    float f=1.-abs(dot(normalize(look),vec3(.59036,0.,-.80714)));
    vec3 tint=mix(vec3(.018,.024,.025),vec3(.016,.014,.010),dark);
    vec3 light=texture2D(picture,uv).rgb*vec3(.97,.90,.77);
    gl_FragColor=vec4(tint+light*(.40+.30*f*f),1.);
    #include <colorspace_fragment>
   }`
 })
 let active=false
 return (camera,enabled,moving,dusk)=>{
  const d=plane.distanceToPoint(camera.position)
  const visible=enabled && d>.17 && camera.position.distanceToSquared(center)<55*55 &&
   frustum.setFromProjectionMatrix(new T.Matrix4().multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse)).intersectsBox(bounds)
  if(active!==visible){
   for(const [m,orig] of panes)m.material=visible?glass:orig
   active=visible
  }
  if(!visible)return
  glass.uniforms.dark.value=Number(dusk)
  eye.position.copy(camera.position).addScaledVector(n,-2*d)
  eye.up.setFromMatrixColumn(camera.matrixWorld,1).reflect(n)
  eye.lookAt(camera.getWorldDirection(new T.Vector3()).reflect(n).add(eye.position))
  eye.updateMatrixWorld()
  const P=eye.projectionMatrix.copy(camera.projectionMatrix)
  // Use the glazing as the near clipping plane to exclude the library interior.
  const clip=plane.clone().applyMatrix4(eye.matrixWorldInverse)
  const row=new T.Vector4(...clip.normal.toArray(),clip.constant-.24)
  const corner=new T.Vector4(Math.sign(row.x),Math.sign(row.y),1,1).applyMatrix4(camera.projectionMatrixInverse)
  row.multiplyScalar(2/row.dot(corner))
  P.elements[2]=row.x;P.elements[6]=row.y;P.elements[10]=row.z+1;P.elements[14]=row.w
  eye.projectionMatrixInverse.copy(P).invert()
  projection.multiplyMatrices(P,eye.matrixWorldInverse)
  const prev=renderer.getRenderTarget()
  for(const [m] of panes)m.visible=false
  try{
   const w=moving?432:864
   target.setSize(w,Math.round(w/T.MathUtils.clamp(camera.aspect,.84,2.4)))
   renderer.setRenderTarget(target);renderer.render(scene,eye)
  }finally{
   renderer.setRenderTarget(prev)
   for(const [m] of panes)m.visible=true
  }
 }
}

// The flags are individually meshed. Emphasize the actual recessed joints,
// riven finish and contact shade in the covered part of the entrance.
function slate(material){
 const m=material.clone()
 if(m.name==='RUL_CARR_Grout')m.color.setHex(0x97938b)
 m.onBeforeCompile=s=>{
  s.vertexShader='varying vec2 slab;\n'+s.vertexShader.replace('#include <begin_vertex>',`#include <begin_vertex>
    vec2 delta=(modelMatrix*vec4(position,1.)).xz-vec2(100.961375,314.32883);
    slab=vec2(dot(delta,vec2(-.8071387,-.5903619)),dot(delta,vec2(.5903619,-.8071387)));`)
  s.fragmentShader=`
   varying vec2 slab;
   float jitter(vec2 p){vec3 q=fract(p.xyx*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
   float fleck(vec2 p){
    vec2 i=floor(p),f=smoothstep(vec2(0.),vec2(1.),fract(p));
    return mix(mix(jitter(i),jitter(i+vec2(1,0)),f.x),mix(jitter(i+vec2(0,1)),jitter(i+vec2(1,1)),f.x),f.y)-.5;
   }
   float footprint(vec2 p,vec2 wh,float w){return 1.-smoothstep(.0,w,length(max(abs(p)-wh,0.)));}
   `+s.fragmentShader.replace('#include <color_fragment>',`#include <color_fragment>
    vec2 p=slab;
    float shadow=.42*(1.-smoothstep(.0,.56,p.y+7.1));
    shadow+=.46*footprint(p-vec2(6.63,-6.5),vec2(.76,.32),.31);
    shadow+=.34*footprint(p-vec2(13.36,.21),vec2(.29,1.01),.33);
    shadow+=.39*footprint(p-vec2(29.55,-.78),vec2(.49,.3),.32);
    shadow+=.32*footprint(vec2(abs(p.x-4.475)-1.265,p.y+1.11),vec2(.77,.17),.46);
    if(p.x>14.) shadow+=.24*footprint(p-vec2(27.8,-5.68),vec2(12.45,.46),.76);
    vec2 grit=p*vec2(12.,17.)+fleck(p*3.)*1.2;
    float fine=1.-smoothstep(.008,.056,length(fwidth(p)));
    diffuseColor.rgb*=(1.-min(.72,shadow))*(1.07+.22*fleck(grit)+.13*fleck(grit*.33)+fine*.28*fleck(grit*7.));
   `)
 }
 m.customProgramCacheKey=()=>'carr-slate'
 return m
}
