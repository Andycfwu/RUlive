// All map coordinates are EPSG:6526 metres. Canvas paths use east and negative north.
export const campuses=['livingston','busch','college-avenue','cook','douglass']
const cache=new Map()
export function rings(text,x,y,factor,vertex){
 const bytes=atob(text)
 let i=0
 function read(){
  let u=0,d=1
  while(i<bytes.length&&d<2**35){
   const a=bytes.charCodeAt(i++);u+=(a&127)*d
   if(a<128)return u
   d*=128
  }
  throw Error('Invalid map integer')
 }
 function delta(){const n=read();return n%2?-(n+1)/2:n/2}
 let nr=0
 while(i<bytes.length){
  const n=read();let a=x*factor,b=y*factor
  if(n<3||n>(bytes.length-i)/2)throw Error('Incomplete ring')
  for(let j=0;j<n;j++){
   a+=delta();b+=delta()
   vertex(a/factor,b/factor,j,n,nr)
  }
  nr++
 }
 return nr
}
function path(blob,x,y,factor,count){
 const p=new Path2D()
 const n=rings(blob,x,y,factor,(e,n,j,len)=>{
  if(!j)p.moveTo(e,-n);else p.lineTo(e,-n)
  if(j===len-1)p.closePath()
 })
 if(!n||(count&&count!==n))throw Error('Invalid shape')
 return p
}
export function parse(raw,campus,url){
 const tiles=new Map()
 if(raw.v!==1||raw.campus!==campus||!Array.isArray(raw.buildings)||!raw.buildings.length||
    !raw.projection||raw.projection.length!==10||!raw.cells||!Object.keys(raw.cells).length||
    !raw.extent?.every(Number.isFinite)||!raw.origin)throw Error('Missing campus map')
 const buildings=raw.buildings.map(([id,owner,name,box,point,area,parts,blob,unit,[e,n]])=>({
  id,owner,name,box,point,area,parts,path:path(blob,e,n,unit,parts.reduce((a,b)=>a+b,0))
 }))
 const byId=new Map(buildings.map(b=>[b.id,b]))
 const cells=Object.entries(raw.cells).map(([key,[src,ix]])=>{
  const [e,n]=key.split('_').map(x=>Number(x)*250)
  if(!Number.isFinite(e+n)||ix.some(j=>!buildings[j]))throw Error('Bad index')
  const tiled=typeof src==='string'
  if(tiled&&!/^[a-f0-9]{64}\.json$/.test(src))throw Error('Bad map tile')
  let layers,source=tiled?null:src
  return {key,bounds:[e,n,e+250,n+250],ix,get ready(){return !!source},
   async load(){
    if(source)return
    if(!tiles.has(src))tiles.set(src,fetch(new URL(src,url),{redirect:'error',credentials:'same-origin'}).then(r=>{
     if(!r.ok)throw Error('Map tile unavailable')
     return r.json()
    }).catch(e=>{tiles.delete(src);throw e}))
    const tile=await tiles.get(src)
    if(!Array.isArray(tile[key])){tiles.delete(src);throw Error('Missing cell')}
    source=tile[key]
   },
   paths(){return source?(layers??=source.map(([t,blob])=>[raw.types[t],path(blob,e,n,100)])):[]}
  }
 })
 return {buildings,byId,cells,campus,origin:raw.origin,extent:raw.extent,projection:raw.projection}
}
export function acquire(base,campus){
 if(!campuses.includes(campus))throw Error('Unsupported campus')
 const url=new URL(campus+'.json',new URL(base||'./map/',base?location.href:import.meta.url))
 if(url.origin!==location.origin)throw Error('Local map only')
 let a=cache.get(url.href)
 if(!a){
  const controller=new AbortController()
  a={controller,users:0,done:false}
  a.promise=fetch(url,{signal:controller.signal,redirect:'error',credentials:'same-origin'}).then(r=>{
   if(!r.ok)throw Error('Map unavailable')
   return r.json()
  }).then(d=>{const map=parse(d,campus,url);a.done=true;return map}).catch(e=>{
   if(cache.get(url.href)===a)cache.delete(url.href)
   throw e
  })
  cache.set(url.href,a)
  if(cache.size>5)for(const [key,entry] of cache)if(!entry.users&&entry.done){cache.delete(key);break}
 }
 a.users++
 return {promise:a.promise,release(){
  if(!--a.users&&!a.done){a.controller.abort();if(cache.get(url.href)===a)cache.delete(url.href)}
 }}
}
export function project(matrix,lon,lat){
 if(!Number.isFinite(lon)||!Number.isFinite(lat)||lon< -74.53||lon> -74.36||lat<40.44||lat>40.55)return null
 const x=(lon+74.45)*10,y=(lat-40.5)*10
 const t=[1,x,y,x*x,x*y,y*y,x*x*x,x*x*y,x*y*y,y*y*y]
 return [0,1].map(j=>matrix.reduce((v,a,i)=>v+a[j]*t[i],0))
}
export function contains(b,p,ctx){
 const [x,y]=p,r=b.box
 return x>=r[0]&&y>=r[1]&&x<=r[2]&&y<=r[3]&&ctx.isPointInPath(b.path,x,-y,'evenodd')
}
export function servicePoints(map,modules,service){
 const halls=service==='dining',rows=halls?modules?.FOOD?.halls:modules?.BUS?.stops
 const pins=[],skipped=[]
 if(!Array.isArray(rows)||!['transit','dining'].includes(service))return {pins,skipped}
 for(const r of rows){
  if(!r||r.campus!==map.campus)continue
  const p=project(map.projection,r.lon,r.lat)
  const b=map.byId.get(r.buildingId)
  // A labeled static platform reference requires both IDs. Never infer a boarding location.
  const paired=!halls&&r.confidence==='inferred'&&!!r.platformId&&!!r.providerId
  let reason
  if(!r.source||!r.name||typeof r.id!=='string'||!r.id||(!paired&&r.confidence!=='verified'))reason='unresolved'
  else if(!p||!map.cells.some(c=>inside(c.bounds,p)))reason='position'
  else if(halls&&(!b?.name||b.owner!==map.campus||Math.hypot(p[0]-b.point[0],p[1]-b.point[1])>120))reason='building'
  else if(pins.some(a=>a.id===r.id))reason='duplicate'
  if(reason){skipped.push([r.id,reason]);continue}
  pins.push({id:r.id,point:halls?b.point:p,name:r.name,building:halls?b:null,kind:halls?'food':'bus',approx:!!paired})
 }
 return {pins,skipped}
}
export const inside=([x,y,X,Y],[e,n])=>e>=x&&n>=y&&e<=X&&n<=Y
export const intersects=([a,b,c,d],[x,y,X,Y])=>!(c<x||d<y||a>X||b>Y)
export function visible(map,box){
 const cells=[],ids=new Set()
 for(const c of map.cells)if(intersects(c.bounds,box)){
  cells.push(c)
  for(const j of c.ix)if(intersects(box,map.buildings[j].box))ids.add(j)
 }
 return {cells,buildings:[...ids].map(j=>map.buildings[j])}
}
