// Local visualization study only. Positions are street-frame metres U, V, NAVD88.
// No objects from this group are written into the building, host or routing layer.
import * as T from 'three'
export function studySite(){
 const G=new T.Group()
 G.name='Excluded site study'
 let seed=41462026
 const R=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296)
 const pick=a=>a[Math.floor(R()*a.length)]
 const tau=2*Math.PI,cos=Math.cos,sin=Math.sin
 const color=(hex,f=1)=>new T.Color(hex).multiplyScalar(f)
 let pos=[],col=[]
 const xyz=(x,y,h)=>new T.Vector3(197.249527+.81903635*x+.57374162*y,h-35,358.6853+.57374162*x-.81903635*y)
 function add(p,t){pos.push(p.x,p.y,p.z);col.push(t.r,t.g,t.b)}
 function tri(a,b,c,t){add(a,t);add(b,t);add(c,t)}
 function quad(a,b,c,d,t){tri(a,b,c,t);tri(c,d,a,t)}
 function finish(name){
    const g=new T.BufferGeometry()
    g.setAttribute('position',new T.Float32BufferAttribute(pos,3))
    g.setAttribute('color',new T.Float32BufferAttribute(col,3))
    g.computeVertexNormals()
    let m=new T.Mesh(g,new T.MeshStandardMaterial({vertexColors:true,roughness:.94,side:T.DoubleSide}))
    m.name=name;m.castShadow=true;m.receiveShadow=true;G.add(m)
    pos=[];col=[]
 }
 const pathX=v=>13.01-.346*v
 // Trial rise from the existing lower walk to the crown and a small roll to the threshold.
 const grade=(u,v)=>v>=0?36.526-.0054*v-.022*Math.max(0,v-7)+(.003+.003*Math.max(0,v-7))*(u-pathX(v)):36.41+.116*Math.max(0,1+v/11.9)+.003*(u-13.01)*Math.max(0,1+v/5)
 const at=(x,y,d=0)=>xyz(x,y,grade(x,y)+d)
 const pave=(a,b,y,Y,c,d=0,depth=.036)=>{
   const v=[at(a[0],y,d),at(a[1],y,d),at(b[1],Y,d),at(b[0],Y,d)]
   quad(...v,c)
   for(let j=0;j<4;j++){
     let s=v[j],e=v[(j+1)%4]
     const lower=x=>x.clone().add(new T.Vector3(0,-depth,0))
     quad(s,lower(s),lower(e),e,c.clone().multiplyScalar(.72))
   }
 }
 const road=(l,r,a,b,t,z,d)=>pave([pathX(a)+l,pathX(a)+r],[pathX(b)+l,pathX(b)+r],a,b,t,z,d)
 const concrete=()=>color(0xb7b2a8,.91+R()*.11)
 const seam=color(0x69635c),mulch=color(0x503b2b)
 road(-2.55,2.55,0,10.45,seam,-.016,.23)
 for(let i=0;i<6;i++){
    const a=i*10.45/6+.009,b=(i+1)*10.45/6-.009
    for(let j=0;j<3;j++)road(-2.54+j*1.70,-.86+j*1.70,a,b,concrete(),0)
    for(const sign of [-1,1]){
        const l=sign<0?-2.73:2.55
        road(l,l+.18,a,b,color(0xb2ac9e),.109,.34)
        road(l-.002,l+.182,a-.009,a+.001,seam,.094,.31)
    }
 }
 road(-2.55,2.55,10.445,10.65,color(0xaba497),.002,.16)
 // Concrete under the tower with joints and the right-hand landing.
 for(let i=0;i<7;i++){
    let a=-12.37+i*12.37/7,b=-12.37+(i+1)*12.37/7
    pave([.06,16.3],[.06,16.3],a,b,seam,-.013,.25)
    for(let j=0;j<9;j++){
        let l=.06+j*16.24/9+.01,r=l+16.24/9-.02
        pave([l,r],[l,r],a+.008,b-.008,concrete())
    }
 }
 // Foreground brick tie. Course follows the transverse walk.
 function H(x,y){return 36.360+.031*(x-9.35)-.012*(y-10.65)}
 for(let j=0;j<36;j++){
    let y=10.65+j*.108
    for(let i=0;i<125;i++){
      let x=-8+i*.216+(j%2)*.108
      const q=(a,b)=>xyz(a,b,H(a,b))
      let c=color(pick([0x90776b,0x977968,0x9d7c71,0x937665,0x9f846f]),.89+.17*R())
      quad(q(x,y),q(x+.207,y),q(x+.207,y+.101),q(x,y+.101),c)
    }
 }
 const p=(x,y)=>xyz(x,y,H(x,y)-.009)
 quad(p(-8,10.64),p(18.39,10.64),p(18.39,14.55),p(-8,14.55),color(0x6b6054))
 road(-6.2,-2.73,.15,10.44,mulch,.031,.22)
 road(2.73,7.2,.15,10.44,mulch,.032,.24)
 finish('Trial rise, edging and beds')
 function branch(a,b,r,t,c){
   let v=b.clone().sub(a).normalize(),i=new T.Vector3(.53,.08,.85).cross(v).normalize(),j=v.clone().cross(i)
   const ring=(o,k,u)=>o.clone().addScaledVector(i,k*cos(u)).addScaledVector(j,k*sin(u))
   for(let l=0;l<6;l++){
      let s=tau*l/6,e=s+tau/6
      quad(ring(a,r,s),ring(a,r,e),ring(b,t,e),ring(b,t,s),c)
   }
 }
 const bark=()=>color(pick([0x483828,0x57402b,0x49372b,0x624836]))
 // Shrub crowns made of irregular overlapping shoots with lighter leaves at tips.
 const leaves=[0x3c581f,0x4f702b,0x405e26,0x506727,0x345120,0x5b7131]
 function crown(x,y,h,r,H,colors,amount){
   const center=xyz(x,y,h)
   const cbase=pick(colors)
   for(let i=0;i<amount;i++){
      const a=R()*tau,w=R()*1.74-.76,d=Math.sqrt(1-w*w),f=.64+.37*R(),c=R()<.66?cbase:pick(colors)
      const point=(scale,b,dz)=>xyz(x+r*d*scale*cos(b),y+r*d*scale*sin(b),h+H*(w*scale+dz))
      const e=point(f,a,0),b=point(f*.56,a-.12,-.22)
      const hue=.58+.26*w+.45*R()
      tri(b,e,point(f*.9,a+.4,-.10),color(c,hue*.58))
      tri(b,point(f*.85,a-.35,.05),e,color(c,hue*.76))
      for(let j=0;j<5;j++){
        let angle=tau*R(),q=.055+.085*R(),u=.018+R()*.031
        const root=e.clone().lerp(b,R()*.56)
        const tip=root.clone().add(new T.Vector3(q*cos(angle),q*(R()-.18),q*sin(angle)))
        const width=new T.Vector3(-u*sin(angle),.012,u*cos(angle)),mid=root.clone().lerp(tip,.54)
        const tint=color(c,hue*(.84+.85*R()))
        tri(root,mid.clone().add(width),tip,tint)
        tri(tip,mid.clone().sub(width),root,tint.clone().multiplyScalar(.74))
      }
   }
 }
 for(let sign of [-1,1]){
    for(let j=0;j<3;j++)for(let i=0;i<12;i++){
       const y=.46+.834*i+R()*.24, x=pathX(y)+sign*(3.23+j*.83+R()*.25)
       const r=.59+.30*R(),H=.40+.22*R()+j*.075
       const h=grade(x,y)+H*.61+.064
       branch(xyz(x,y,h-H-.14),xyz(x+.014,y,h+.08),.047,.014,bark())
       crown(x,y,h,r,H,leaves,115)
    }
 }
 for(let i=0;i<20;i++){
    let x=16.7+R()*6,y=R()*3
    crown(x,y,37.25+R()*.55,.97,.92,[0x3a5724,0x40582a,0x516232],100)
 }
 // Loose clusters beyond the main hedgerow.
 for(let i=0;i<32;i++){
    const x=19+R()*9,y=2.8+R()*3.9
    crown(x,y,36.86+R()*.96,1.23,.88,[0x3b5b27,0x456139,0x546836],82)
 }
 for(let i=0;i<15;i++){
    let y=8.3+R()*1.36, x=pathX(y)+5.66+R()*.52
    crown(x,y,36.95+R()*.24,.85,.77,[0x435c24,0x6c823e,0x778442],109)
 }
 finish('Layered hedges')
 // Irregular pines. Each tier carries a whorl of branches and finer hanging sprays.
 function pine(x,y,z,H,D){
    const base=xyz(x,y,z),peak=xyz(x+.23,y-.3,z+H)
    branch(base,peak,.21,.029,bark())
    for(let tier=0;tier<17;tier++){
      const s=.125+.050*tier, origin=base.clone().lerp(peak,s)
      const a=tau*R()
      for(let i=0;i<6;i++){
        const t=a+i*tau/6+R()*.55,L=D*(.78+R()*.36)*Math.pow(1-(s-.18),.58)
        const rad=new T.Vector3(cos(t),0,sin(t))
        const side=new T.Vector3(-sin(t),0,cos(t))
        const tip=origin.clone().addScaledVector(rad,L)
        tip.y+=L*(R()*.37-.025)
        branch(origin,tip,.05*(1-s)+.012,.011,bark())
        for(let k=0;k<9;k++){
          let f=.24+.081*k
          let b=origin.clone().lerp(tip,f)
          const dir=rad.clone().multiplyScalar(.55).addScaledVector(side,(k%2?1:-1)*(.36+.64*R()))
          const l=.41+L*.40*(1-f)+.22*R()
          let q=b.clone().addScaledVector(dir,l)
          q.y+=l*(.3+R()*.7)
          const tone=color(pick([0x203c2b,0x23402b,0x374e29,0x354c32,0x2b4424]),.76+.49*R())
          for(let j=0;j<12;j++){
             const root=b.clone().lerp(q,R()*.84)
             const end=root.clone().lerp(q,.55+R()*.67).addScaledVector(side,(R()-.5)*.57)
             end.y+=(R()-.53)*.54
             let r=.03+R()*.105
             const spread=new T.Vector3(r*cos(j),r*(R()-.74),r*sin(j))
             tri(root.clone().add(spread),root.clone().sub(spread),end,tone.clone().multiplyScalar(.64+.88*R()))
          }
        }
      }
    }
 }
 pine(19.45,2.75,36.17,11.8,3.45)
 pine(22.4,1.25,36.01,10.2,3.55)
 pine(25.5,2.1,36.12,8.9,3.14)
 pine(17.8,4.62,36.17,7.1,2.05)
 pine(23.1,4.65,36.15,8.7,3.5)
 pine(28.1,5.5,36.2,5.66,2.8)
 for(let i=0;i<24;i++){
    let x=24+R()*8,y=3.25+R()*3.7
    crown(x,y,36.94+R()*.6,1.1,.83,[0x396228,0x426331,0x628039],75)
 }
 for(let i=0;i<20;i++){
    let x=3+R()*3.1,y=1.6+R()*2.4
    crown(x,y,37.02+R()*.48,.98,1.14,[0x497433,0x4a7735,0x58752d],76)
 }
 finish('Pines')
 return G
}
