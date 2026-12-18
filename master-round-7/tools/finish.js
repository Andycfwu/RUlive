// Local world-space texture variation for both before and after views.
function terrainFinish(sceneRoot){
 const seen=new Set()
 sceneRoot.traverse(node=>{
 if(!node.isMesh||seen.has(node.material))return
 const m=node.material,grass=['Lawn','Turf','Meadow'].includes(m.name)
 if(!grass&&m.name!=='R7_Terrace')return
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
