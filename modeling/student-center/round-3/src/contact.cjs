const master='../../../master-round-2/',deps='../'+master+'node_modules/'
const {NodeIO}=require(deps+'@gltf-transform/core'),{ALL_EXTENSIONS}=require(deps+'@gltf-transform/extensions'),{prune}=require(deps+'@gltf-transform/functions')
const fs=require('fs'),T=require(deps+'three'),assert=require('node:assert/strict')
const hash=p=>require('crypto').createHash('sha256').update(fs.readFileSync(p)).digest('hex')
function csv(name){
 const [head,...rows]=fs.readFileSync(master+'sources/'+name+'.csv','utf8').trim().split(/\r?\n/)
 return rows.map(row=>Object.fromEntries(row.split(',').map((v,i)=>[head.split(',')[i],v])))
}
;(async()=>{
 const io=new NodeIO().registerExtensions(ALL_EXTENSIONS)
 const file=master+'assets/RuLive-Master.glb',doc=await io.read(file),scene=doc.getRoot().listScenes()[0]
 assert.equal(hash('../model.glb'),JSON.parse(fs.readFileSync(master+'sources/revisions.json')).LSC)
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
 await doc.transform(prune())
 await io.write('.work/ground.glb',doc)
})()
