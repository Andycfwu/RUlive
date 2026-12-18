// Authoring space is Y up, +X along the recorded azimuth, +Z to its right.
// Geometry coordinates are metres, except the unit crowns scaled by their evidence.
const T=require('../../master-round-5/node_modules/three')
const sharp=require('../../master-round-5/node_modules/sharp')
const tiles=['grid','iron','square','seam','banner','panel','rust','tread']
async function atlas(){
 const image=['<svg width="2048" height="1024" xmlns="http://www.w3.org/2000/svg">']
 const rect=(x,y,w,h,c)=>image.push('<rect x="'+x+'" y="'+y+'" width="'+w+'" height="'+h+'" fill="#'+c+'"/>')
 const circle=(x,y,r,c)=>image.push('<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="#'+c+'"/>')
 for(let i=0;i<tiles.length;i++){
  image.push('<g transform="translate('+i%4*512+' '+Math.floor(i/4)*512+')">')
  rect(0,0,512,512,'574e41')
  if(i===0){
   rect(18,18,476,476,'94765c')
   for(let y=34;y<473;y+=36)for(let x=34;x<473;x+=36){
    rect(x,y,24,24,'c5ac8b');rect(x,y,22,22,'241f1c')
   }
  }
  if(i===1){
   for(const [r,c] of [[256,'42352c'],[240,'ac7450'],[223,'512f25'],[215,'915a3e']])circle(256,256,r,c)
   for(let x=50;x<468;x+=23)for(let y=50;y<468;y+=23)if(Math.hypot(x-256,y-256)<196)circle(x,y,7,'694333')
   for(const x of [61,451])circle(x,256,10,'2d231e')
  }
  if(i===2){
   rect(14,14,484,484,'b5aa95');rect(24,24,464,464,'e1d6c4')
   for(const x of [42,470])for(const y of [42,470])circle(x,y,5,'766d62')
  }
  if(i===4){
   rect(0,0,512,512,'bd1233')
   image.push('<path fill="#fff9ee" d="M64 156H350L420 189V245L357 270L419 323H457V360H321L242 277H202V323H235V360H64V323H105V193H64ZM202 194V241H300L321 230V204L300 194Z" fill-rule="evenodd"/>')
  }
  if(i===6){
   rect(8,8,496,496,'8c4e31')
   for(let x=25;x<500;x+=18)for(let y=25;y<500;y+=18)rect(x,y,12,5,'703d29')
   for(const x of [34,478])circle(x,256,7,'432c22')
  }
  if(i===7){
   rect(0,0,512,512,'938c83')
   for(let x=0;x<512;x+=6)for(let y=0;y<512;y+=170)
    image.push('<path d="M'+x+' '+y+'l3 85 -3 85 -3 -85z" fill="#696867"/>')
  }
  if(i===5){
   rect(0,0,512,512,'b2bdc6')
   for(let x=9;x<505;x+=62)for(let y=9;y<505;y+=31)rect(x,y,60,30,'223748')
  }
  image.push('</g>')
 }
 image.push('</svg>')
 return sharp(Buffer.from(image.join(''))).png().toBuffer()
}
const vec=a=>new T.Vector3(...a),tau=Math.PI*2,iron='282a2a',charcoal='373a39'
class Kit{
 constructor(){this.groups={}}
 tri(c,a,b,d,uv,tile){
  const g=this.groups[tile==='brick'||tile==='earth'?tile:uv?'atlas':'solid']??={p:[],n:[],rgb:[],uv:[]}
  const n=vec(b).sub(vec(a)).cross(vec(d).sub(vec(a)))
  if(n.lengthSq()<1e-17)return
  n.normalize()
  const rgb=new T.Color('#'+c).toArray()
  for(const v of [a,b,d]){g.p.push(...v);g.n.push(n.x,n.y,n.z);g.rgb.push(...rgb)}
  if(uv)for(const [u,v] of uv){
   const i=tiles.indexOf(tile)
   if(i<0)g.uv.push(u,v)
   else g.uv.push((i%4+.012+.976*u)/4,(Math.floor(i/4)+.012+.976*v)/2)
  }
 }
 quad(c,a,b,d,e,tile){
  this.tri(c,a,b,d,tile&&[[0,0],[1,0],[1,1]],tile)
  this.tri(c,a,d,e,tile&&[[0,0],[1,1],[0,1]],tile)
 }
 shape(c,g,x,y,z,angle=0,axis='X'){
  if(angle)g['rotate'+axis](angle)
  const p=(g.index?g.toNonIndexed():g).translate(x,y,z).attributes.position.array
  for(let i=0;i<p.length;i+=9)this.tri(c,p.slice(i,i+3),p.slice(i+3,i+6),p.slice(i+6,i+9))
 }
 box(c,x,y,z,w,h,d,angle,axis){this.shape(c,new T.BoxGeometry(w,h,d),x,y,z,angle,axis)}
 tube(c,a,b,r,r2=r,n=8){
  const d=vec(b).sub(vec(a)),mid=vec(a).lerp(vec(b),.5)
  const g=new T.CylinderGeometry(r2,r,d.length(),n)
  g.applyQuaternion(new T.Quaternion().setFromUnitVectors(new T.Vector3(0,1,0),d.normalize()))
  this.shape(c,g,mid.x,mid.y,mid.z)
 }
 disc(c,y,h,r,r2=r,n=24){this.tube(c,[0,y,0],[0,y+h,0],r,r2,n)}
 base(a,r,top,c){
  const rim=a.rim.map((h,i)=>[r*Math.cos(tau*i/16),h,r*Math.sin(tau*i/16)])
  rim.forEach(([x,y,z],i)=>{
   const [X,Y,Z]=rim[(i+1)%16]
   this.quad(c,[x,y,z],[x,top,z],[X,top,Z],[X,Y,Z])
  })
  this.disc(c,top-.002,.003,r,r,16)
 }
 bench(a){
  let l=0
  for(const x of [-.747,.747]){
   for(const z of [-.193,.193]){
    const y=a.feet[l++]
    this.tube(iron,[x,y,z],[x,y+.012,z],.043)
    this.tube(charcoal,[x,y+.01,z],[x,.445,z*.96],.016)
   }
   const path=[[-.32,.86],[-.21,.57],[-.15,.429],[.18,.44],[.227,.50],[.22,.604],[.18,.64],[-.20,.64]]
   for(let j=1;j<path.length;j++)this.tube(iron,[x,...path[j-1].slice().reverse()],[x,...path[j].slice().reverse()],.016)
  }
  for(const [y,z] of [[.41,.17],[.40,-.17],[.852,-.318]])this.box(iron,0,y,z,1.84,.027,.031)
  for(let i=0;i<47;i++){
   const x=(i-23)*.039
   this.box(charcoal,x,.438,.002,.025,.026,.41,-.02)
   this.box(iron,x,.644,-.256,.025,.46,.022,-.302)
   this.box(iron,x,.417,.21,.025,.065,.022,.36)
  }
 }
 basket(a){
  this.base(a,.253,.09,iron)
  this.disc('181b1c',.082,.80,.223,.273)
  for(let i=0;i<28;i++){
   const t=i*tau/28
   this.box(charcoal,.269*Math.sin(t),.493,.269*Math.cos(t),.036,.85,.036,t,'Y')
  }
  for(const y of [.101,.761,.874])this.disc(iron,y,.034,.312)
  this.disc('141718',.91,.01,.249)
  for(const x of [-.205,.205])this.box(iron,x,.951,0,.035,.156,.056)
  this.disc(charcoal,1.009,.04,.246,.227)
 }
 planter(a){
  this.base(a,.22,.073,'a2947c')
  this.disc('cabb9e',.072,.546,.22,.36,32)
  for(const y of [.16,.33,.52,.58])this.disc('ded5bf',y,.031,.214+.269*y)
  this.disc('4c382b',.612,.01,.327)
  this.tuft(0,.618,0,.81,true)
 }
 tuft(x,y,z,h,pot){
  for(let j=0;j<30;j++){
   const t=j*2.39996, u=Math.cos(t),v=Math.sin(t),r=.104+.20*((j*17)%31)/31
   const H=h*(.52+.36*((j*11)%31)/31),C=pot?['596834','768047','9a9c76','6f7666'][j%4]:['a87a3c','c49450','ddbb7a','b38d54'][j%4]
   const pt=(k,w,e)=>[x+k*u-w*v,y+e,z+k*v+w*u]
   this.quad(C,pt(.08,-.018,0),pt(.08,.018,0),pt(r*.63,.018,H*.7),pt(r*.63,-.018,H*.7))
   this.tri(C,pt(r*.63,.018,H*.7),pt(r*.63,-.018,H*.7),pt(r,0,H))
   if(j%4===2)this.tube(pot?'a54b51':'e3c38d',pt(.75*r,0,.83*H),pt(r,0,H+.04),.023,.004,4)
  }
 }
 lantern(a){
  this.base(a,.26,.135,'b19d80')
  for(const [y,h,r,top,c] of [[.13,.15,.142,.139,iron],[.26,3.37,.057,.045,iron],[3.62,.19,.13,.155,iron],[3.81,.44,.136,.14,'eae4cf'],[4.25,.045,.43,.43,iron],[4.29,.097,.43,.088,charcoal],[4.38,.045,.045,.045,iron]])this.disc(c,y,h,r,top)
  for(const y of [2.43,3.36])this.box(iron,.249,y,0,.53,.023,.023)
  this.quad('ffffff',[.073,3.35,0],[.493,3.35,0],[.493,2.44,0],[.073,2.44,0],'banner')
 }
 rack(a){
  for(let i=0;i<7;i++){
   const x=(i-3)*.78
   for(const j of [-1,1]){
    const h=a.rack[2*i+(j>0?1:0)]
    this.tube('6c7375',[x,h,.21*j],[x,h+.022,.21*j],.066,.066,12)
    this.tube('989d9f',[x,h+.012,.21*j],[x,.146,0],.024)
   }
   if(i===6)continue
   const pt=t=>[x+.39*(1-Math.cos(t)),.147+.688*Math.sin(t),0]
   for(let j=0;j<16;j++)this.tube('a9aca9',pt(Math.PI*j/16),pt(Math.PI*(j+1)/16),.028)
  }
 }
 seatWall(a){
  for(const [x,z,w,d,h] of a.segments){
   const base=[[-1,-1],[1,-1],[1,1],[-1,1]].map(([i,j],k)=>[x+i*w*.5,h[k],z+j*d*.5])
   const top=base.map(([u,y,v])=>[u,.477,v])
   for(let j=0;j<4;j++)this.quad('bfb6aa',base[j],base[(j+1)%4],top[(j+1)%4],top[j])
   this.quad('d1c6b5',...top)
  }
 }
 wall(a){
  const lerp=(a,b,t)=>vec(a).lerp(vec(b),t).toArray()
  function pt(edge,f,y){const p=lerp(edge[0],edge[1],f);p[1]=y??p[1];return p}
  // The stone cap stays level above independently fitted lower courses.
  const top=Math.max(...a.edges.flat().map(p=>p[1]))+.54
  for(let i=1;i<a.edges.length;i++)for(let j=0;j<4;j++){
   const cap=j===3,w=cap?.06:0,h=top-[.42,.25,.08,0][j],low=j?h-(cap?.076:.167):undefined
   const edge=t=>a.edges[i-1].map((p,k)=>lerp(p,a.edges[i][k],t))
   const a1=edge(.004),b1=edge(.996),b=[pt(a1,-w,low),pt(a1,1+w,low),pt(b1,1+w,low),pt(b1,-w,low)]
   const u=b.map(([x,y,z])=>[x,h,z])
   const c=cap?'b3a58f':['c5b9a5','b5aa98','c5baa8','c8bfae'][(i+3*j)%4]
   for(let k=0;k<4;k++){const l=(k+1)%4;this.quad(c,b[k],u[k],u[l],b[l])}
   this.quad(c,...u)
  }
 }
 solar(a){
  const height=(x,z,i=z>0?0:1)=>{const [m,n,k]=a.planes[i].fit;return m*x-z*n+k-a.H}
  const beam=(x,z)=>[x,height(x,z)-.21,z]
  for(const [x,h] of a.posts){
   this.tube('bab5a6',[x,h-a.H,0],[x,h-a.H+.54,0],.35,.339,16)
   const y=height(x,0)-.22
   this.box('878f93',x,(y+h-a.H+.54)/2,0,.29,y-h+a.H-.54,.34)
   for(const sign of [-1,1]){
    this.tube('a3a9aa',[x,y-1.24,0],beam(x,sign*3.1),.096,.09,6)
    this.tube('9aa2a2',[x,y,0],beam(x,sign*6.13),.127,.12,6)
   }
  }
  for(let i=0;i<2;i++){
   const s=i?-1:1
   const top=(x,z,dy=0)=>[x,height(x,z,i)+dy,z]
   for(let j=0;j<6;j++){
    const z=s*(j+.5)*1.027
    this.tube('8b9498',top(-47.43,z,-.13),top(47.43,z,-.13),.08,.08,6)
   }
   for(let k=0;k<48;k++)for(let j=0;j<3;j++){
    const x=-47.43+k*94.86/48,r=x+94.86/48-.018,z=s*(.033+2.046*j),v=z+s*2.023
    const q=[top(x,z),top(r,z),top(r,v),top(x,v)]
    this.quad('ffffff',...q,'panel')
    this.quad('a1a8a9',...q.map(([x,y,z])=>[x,y-.064,z]))
    for(let m=0;m<4;m++){
     const [ax,ay,az]=q[m],[bx,by,bz]=q[(m+1)%4]
     this.quad('acb4b7',q[m],q[(m+1)%4],[bx,by-.064,bz],[ax,ay-.064,az])
    }
   }
  }
 }
 multi(a){
  const height=a.dimensions[2]
  for(let i=0;i<5;i++){
   const angle=tau*i/5-.83,dx=Math.cos(angle),dz=Math.sin(angle)
   const pt=(r,h)=>[dx*r,h*height,dz*r]
   this.tube('66503d',pt(.062,.001),pt(.25,.32),.073,.044)
   this.tube('614633',pt(.25,.32),pt(.88,.72),.046,.024)
   this.tube('624a3a',pt(.45,.45),pt(1.3,.64),.032,.019)
   const colors=['75804c','7c8542','63703d','73783d','63804d']
   this.shape(colors[i],new T.IcosahedronGeometry(1,1).scale(.926,height*.235,.926),dx*.85,height*(.681+.064*Math.sin(angle)),dz*.85,angle,'Y')
  }
  this.shape('78834c',new T.IcosahedronGeometry(1,1).scale(1.25,height*.21,1.25),0,height*.79,0)
 }
 crown(index){
  const t=index*.873
  this.tube('625543',[0,0,0],[0,.69,0],.062,.022)
  const colors=[['506439','63794b','77864a','88954f'],['3e5630','59703c','60743e','72874c'],['626b37','768145','8e9755','9fa552']][index]
  for(let i=0;i<9;i++){
   const alpha=i*2.4+t,d=i===8?0:(i<5?.5:.32),x=Math.sin(alpha)*d,z=Math.cos(alpha)*d
   const y=i===8?.806:.497+i*.037
   this.tube('69563d',[0,.28+i*.026,0],[x,y,z],.035,.016,5)
   const g=new T.IcosahedronGeometry(1,i===8?1:0).scale(.481,.206,.482)
   this.shape(colors[(i+index)%4],g,x,y,z,alpha,'Y')
  }
 }
 build(a){
  if(a.parts)for(const tri of a.parts){
   const q=tri.map(v=>v.slice(0,3)),uv=tri.map(v=>v.slice(3))
   this.tri('ffffff',...q,uv,a.tile)
  }
  if(a.bed)a.bed.forEach((h,i)=>this.tuft(-2.56+Math.floor(i/3)*5.12/13,h+.005,(i%3-1)*.39,.86+.09*Math.cos(i),false))
  const fn={'return seat wall':'seatWall','wave rack':'rack','multi-stem tree':'multi','bench':'bench','fluted pot':'planter','litter basket':'basket','banner lantern':'lantern','parking canopy':'solar','curved seat wall':'wall'}[a.type]
  if(fn)this[fn](a)
  return this
 }
}
module.exports={Kit,atlas}
