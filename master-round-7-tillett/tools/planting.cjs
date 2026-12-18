// Master-owned geometry. Adapted branching and leaf construction from tower-fit/src/site.js.
// Replant at actual surface heights, keeping stems and low shoots clear of walks.
const T=require('../../master-round-5/node_modules/three'),fs=require('node:fs')
module.exports=function landscape(rows){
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
      for(let j=0;j<3;j++){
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
          for(let j=0;j<10;j++){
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

 for(const [kind,x,y,z,h,r] of rows){
   if(kind==='pine'){pine(x,y,z-.08,h+.08,r);continue}
   const hedge=kind==='hedge',c=hedge?leaves:[0x385620,0x405d27,0x375622,0x536d2c,0x486527]
   branch(xyz(x,y,z-.08),xyz(x+.032,y,z+h*.67),.042,.014,bark())
   crown(x,y,z+h*.51,r,h*.51,c,hedge?94:69)
 }
 const g=new T.BufferGeometry()
 g.setAttribute('position',new T.Float32BufferAttribute(pos,3))
 g.computeVertexNormals()
 return {POSITION:g.attributes.position.array,NORMAL:g.attributes.normal.array,COLOR_0:new Float32Array(col)}
}
