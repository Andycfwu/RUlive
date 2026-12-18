import * as T from 'three'

// Read userData authored with the GLB. Older releases use their original controls.
export function outdoors(model,places,surfaces){
 const tiles=model.children.filter(n=>n.userData.outdoorTile)
 const meta=tiles.find(n=>n.userData.outdoorViews)?.userData
 if(!meta)return null
 for(const [id,views] of Object.entries(meta.outdoorViews))places[id]?.views.push(...views)
 const walkable=new Set(meta.floors)
 // Use the same floor allowlist as the exported support tests. Terrace
 // walls, vertical seams and seats in the older terrain groups are solids.
 surfaces.length=0
 model.traverse(m=>{
  if(!m.isMesh)return
  let p=m
  while(p!==model&&!walkable.has(p.userData.name||p.name))p=p.parent
  if(p!==model){surfaces.push(m);m.base=m.material}
 })
 const leaves=[],details=[],fixed=new Map()
 const cell=(x,z)=>Math.floor(x/6)*10000+Math.floor(z/6)
 function index(map,box,obstacle){
  const [x,z,X,Z]=box
  for(let i=Math.floor(x/6);i<=Math.floor(X/6);i++)for(let j=Math.floor(z/6);j<=Math.floor(Z/6);j++){
   const k=i*10000+j
   if(!map.has(k))map.set(k,[])
   map.get(k).push(obstacle)
  }
 }
 // Collision shapes are independent of visual LOD.
 for(const tile of tiles){
  const groups=new Map()
  for(const node of tile.children.slice()){
   const {variant,kind,obstacles}=node.userData
   for(const [x,z,X,Z,r,y,Y] of obstacles||[]){
    const w=r+.224
    index(fixed,[Math.min(x,X)-w,Math.min(z,Z)-w,Math.max(x,X)+w,Math.max(z,Z)+w],[x,z,X,Z,w,y,Y])
   }
   if(variant!=null){
    if(!groups.has(variant))groups.set(variant,[])
    groups.get(variant).push(node)
   }else if(!['parking canopy','curved seat wall','brick apron','grass border'].includes(kind)){
    details.push([node,new T.Box3().setFromObject(node).getCenter(new T.Vector3()),node.userData.surface?85:185])
   }
  }
  for(const group of groups.values()){
   const first=group[0],geo=first.geometry
   const batch=new T.InstancedMesh(geo,first.material,group.length)
   batch.name='Inferred canopy';batch.receiveShadow=batch.castShadow=true
   group.forEach((node,i)=>{node.updateMatrix();batch.setMatrixAt(i,node.matrix);tile.remove(node)})
   tile.add(batch);batch.computeBoundingSphere()
   const far=new T.IcosahedronGeometry(1,0).scale(.93,.355,.93).translate(0,.635,0)
   const colors=[]
   for(let i=0;i<far.attributes.position.count;i++)colors.push(.132,.194,.064)
   far.setAttribute('color',new T.Float32BufferAttribute(colors,3))
   leaves.push([batch,geo,far])
  }
 }
 let built=false
 // Build the walk index on first use. Retain actual wall/rail openings and
 // vertical separation. Never turn a building's bounding box into a blocker.
 const legacy=new Map()
 function prepare(){
  const v=new T.Vector3()
  model.updateMatrixWorld(true)
  const surfacesSet=new Set(surfaces)
  for(const root of model.children){
   const name=root.userData.name||root.name
   if(root.userData.outdoorTile||/Trees review|Crowns| Planting$|Datum|Painted lines|skirt|Cut edge/.test(name))continue
   root.traverse(m=>{
    if(!m.isMesh||surfacesSet.has(m)||m.isInstancedMesh)return
    const g=m.geometry,attr=g.attributes.position,ix=g.index?.array
    const pts=new Float32Array(attr.count*3)
    for(let i=0;i<attr.count;i++){
     v.fromBufferAttribute(attr,i).applyMatrix4(m.matrixWorld)
     pts[3*i]=v.x;pts[3*i+1]=v.y;pts[3*i+2]=v.z
    }
    const count=ix?ix.length:attr.count
    for(let i=0;i<count;i+=3){
     const a=(ix?ix[i]:i)*3,b=ix?ix[i+1]*3:a+3,c=ix?ix[i+2]*3:a+6
     const x=pts[a],y=pts[a+1],z=pts[a+2],X=pts[b],Y=pts[b+1],Z=pts[b+2],u=pts[c],h=pts[c+1],w=pts[c+2]
     const low=Math.min(y,Y,h),high=Math.max(y,Y,h)
     if(low>9||high< -4||high-low<.02)continue
     index(legacy,[Math.min(x,X,u)-.23,Math.min(z,Z,w)-.23,Math.max(x,X,u)+.23,Math.max(z,Z,w)+.23],
      [x,y,z,X,Y,Z,u,h,w,low,high])
    }
   })
  }
  built=true
 }
 function near(px,pz,x,z,X,Z,r){
  const dx=X-x,dz=Z-z
  const t=Math.min(1,Math.max(0,((px-x)*dx+(pz-z)*dz)/(dx*dx+dz*dz||1)))
  return (px-x-dx*t)**2+(pz-z-dz*t)**2<r*r
 }
 function hit(x,z,h){
  if(!built)prepare()
  const key=cell(x,z)
  for(const [a,b,c,d,w,y,Y] of fixed.get(key)||[])if(h+.18<Y&&h+1.72>y&&near(x,z,a,b,c,d,w))return 'site'
  for(const p of legacy.get(key)||[]){
   if(p[9]>h+1.72||p[10]<h+.265)continue
   // Intersect the triangle with a horizontal body slice, including thin rails.
   const y=(Math.max(h+.265,p[9])+Math.min(h+1.72,p[10]))*.5
   let a,b
   for(let i=0;i<9;i+=3){
    const j=(i+3)%9
    if((p[i+1]>y)===(p[j+1]>y))continue
    const t=(y-p[i+1])/(p[j+1]-p[i+1]),u=p[i]+(p[j]-p[i])*t,v=p[i+2]+(p[j+2]-p[i+2])*t
    if(a!==undefined&&near(x,z,a,b,u,v,.21))return 'existing'
    a=u;b=v
   }
  }
  return ''
 }
 return {hit,update(camera,relief){
  for(const [batch,near,far] of leaves){
   const s=batch.boundingSphere
   batch.geometry=s.center.distanceTo(camera.position)-s.radius<180?near:far
  }
  for(const [node,centre,range] of details)
   node.visible=(!relief||!node.userData.surface)&&camera.position.distanceToSquared(centre)<range*range
  for(const t of tiles)for(const n of t.children)if(n.userData.kind==='brick apron')n.visible=!relief
 }}
}
