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
