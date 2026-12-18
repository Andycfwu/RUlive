const master='../../../master-round-4/',deps='../'+master+'node_modules/'
const {NodeIO}=require(deps+'@gltf-transform/core'),{ALL_EXTENSIONS}=require(deps+'@gltf-transform/extensions'),{prune}=require(deps+'@gltf-transform/functions')
const fs=require('fs'),T=require(deps+'three'),assert=require('node:assert/strict')
const hash=p=>require('crypto').createHash('sha256').update(fs.readFileSync(p)).digest('hex')
function csv(name){
 const [head,...rows]=fs.readFileSync('../../../master-round-2/sources/'+name+'.csv','utf8').trim().split(/\r?\n/)
 return rows.map(row=>Object.fromEntries(row.split(',').map((v,i)=>[head.split(',')[i],v])))
}
;(async()=>{
 const io=new NodeIO().registerExtensions(ALL_EXTENSIONS)
 const file=master+'assets/RuLive-Master.glb',doc=await io.read(file),scene=doc.getRoot().listScenes()[0]
 assert.equal(hash(file),"650267472cfdf5a28c075fb321f1f7b2beac57cb8eed23ae9d023e311d2a5f1a")
 const ground=[]
 for(const n of scene.listChildren()){
  if(!/^(Terrain \/ South|Paths \/ Student Center|Terrain \/ (Unclassified ground|Planting and lawns)|Paths \/ Walks|Streets \/ (Pavement|Curbs))/.test(n.getName())){scene.removeChild(n);continue}
  for(const p of n.getMesh().listPrimitives()){
   const g=new T.BufferGeometry().setAttribute('position',new T.BufferAttribute(p.getAttribute('POSITION').getArray(),3))
   g.setIndex(new T.BufferAttribute(p.getIndices().getArray(),1))
   const m=new T.Mesh(g,new T.MeshBasicMaterial({side:T.DoubleSide}));m.name=n.getName()
   m.matrixWorld.fromArray(n.getWorldMatrix());ground.push(m)
  }
 }
 const records=[]
 function check(row,offset=0){
  const street=row.entry=='Street',a=36*Math.PI/180
  const u=street?.00481064:0,v=street?.99998843:-1
  const e=+row.E+offset*(u*Math.cos(a)+v*Math.sin(a)),n=+row.N+offset*(-u*Math.sin(a)+v*Math.cos(a))
  const ray=new T.Raycaster(new T.Vector3(e-155235,4,187849-n),new T.Vector3(0,-1,0))
  const hit=ray.intersectObjects(ground,false)[0],h=hit.point.y+35,mm=(h-row.target_H)*1000
  records.push([row.entry||'landing',row.station||row.line+' '+row.order,offset,e,n,h,+row.target_H,mm,hit.object.name])
  assert(Math.abs(mm)<.5,JSON.stringify(records.at(-1)))
 }
 for(const row of csv('landing'))check(row)
 for(const row of csv('stations')){
  check(row)
  if(/^(pair|opening)/.test(row.station))check(row,.1)
 }
 fs.writeFileSync('contact.csv',['location,station,outward_m,E,N,master_H,target_H,difference_mm,mesh',...records.map(v=>v.join(','))].join('\n')+'\n')
 console.log('master',hash(file))
 for(const group of ['landing','end_wall','opening','pair','original_probe']){
  const subset=records.filter(r=>r[0]==group||r[1].startsWith(group))
  console.log(group,subset.length,'max abs mm',Math.max(...subset.map(r=>Math.abs(r[7]))))
 }
 const probes=JSON.parse(fs.readFileSync('.work/probes.json'))
 function shoot({E,N},surfaces){
  const r=new T.Raycaster(new T.Vector3(E-155235,4,187849-N),new T.Vector3(0,-1,0))
  const hit=r.intersectObjects(surfaces,false)[0]
  assert(hit,JSON.stringify({E,N}))
  return [hit.point.y+35,hit.object.name]
 }
 const rows=probes.filter(p=>p.group==='approach'&&!p.name.startsWith('perimeter'))
 for(const p of probes){
  ;[p.now,p.mesh]=shoot(p,ground)
  p.H??=p.now
  if(p.name.startsWith('pier_')||p.name==='passage'&&p.x<-6.3)assert.match(p.mesh,/Paths \/ Student Center/)
 }
 // A temporary triangulation only. No paving enters the building GLB.
 const sorted=k=>Array.from(new Set(rows.map(p=>p[k]))).sort((a,b)=>a-b)
 const xs=sorted('x'),ds=sorted('d')
 const points=ds.flatMap(d=>xs.map(x=>rows.find(p=>p.d===d&&p.x===x)))
 const box=probes.filter(p=>p.name.startsWith('perimeter_'))
 const preview=[],pos=points.flatMap(p=>[p.E-155235,p.H-35,187849-p.N]),idx=[]
 for(let i=0;i<ds.length-1;i++)for(let j=0;j<xs.length-1;j++){
  const a=i*xs.length+j,b=a+xs.length
  idx.push(a,b,b+1,a,b+1,a+1)
  if(xs[j]>=box[0].x&&xs[j+1]<=box[1].x&&ds[i]>=box[0].d&&ds[i+1]<=0)preview.push(a,b,b+1,a,b+1,a+1)
 }
 fs.writeFileSync('.work/patch.json',JSON.stringify({pos,idx,preview}))
 const g=new T.BufferGeometry().setAttribute('position',new T.Float32BufferAttribute(pos,3));g.setIndex(idx)
 const patch=new T.Mesh(g,new T.MeshBasicMaterial({side:T.DoubleSide}))
 for(const p of probes){
  if(p.group==='stations'){
   p.test=p.name.startsWith('Street')?shoot(p,[patch])[0]:p.now
   assert(Math.abs(p.test-p.H)<.00001)
  }
  if((p.group==='site'||p.group==='grade')&&p.x>-7.98&&p.x<1.79&&p.d<9.99){
   p.H=shoot(p,[patch])[0]
  }
 }
 const fmt=a=>a.map(v=>typeof v=='number'?v.toFixed(6):v).join(',')
 for(const group of ['stations','approach','grade','site']){
  const header='name,x,d,E,N,current_H,target_H,change_mm,current_mesh,exposure_now_m,exposure_target_m,tested_H'
  const data=probes.filter(p=>p.group===group).map(p=>{
   const b=p.name.startsWith('Plaza')?35.26:36.67
   return fmt([p.name,p.x,p.d,p.E,p.N,p.now,p.H,1000*(p.H-p.now),p.mesh,b-p.now,b-p.H,p.test??''])
  })
  fs.writeFileSync(group+'.csv',[header,...data].join('\n')+'\n')
 }
 for(const tag of ['Street','Plaza','pier_1','pier_2','passage']){
  const a=probes.filter(p=>p.name.startsWith(tag))
  console.log(tag,a.length,'current H min/max',Math.min(...a.map(r=>r.now)),Math.max(...a.map(r=>r.now)),...(a[0].test===undefined?[]:['max abs test mm',Math.max(...a.map(r=>Math.abs(r.test-r.H)*1000))]))
 }
 await doc.transform(prune())
 await io.write('.work/ground.glb',doc)
})()
