const master='../../../master-round-6/',deps='../../../../master-round-5/node_modules/'
const {NodeIO}=require(deps+'@gltf-transform/core'),{ALL_EXTENSIONS}=require(deps+'@gltf-transform/extensions')
const fs=require('fs'),T=require(deps+'three'),assert=require('node:assert/strict')
const hash=p=>require('crypto').createHash('sha256').update(fs.readFileSync(p)).digest('hex')
const fmt=a=>a.map(v=>typeof v=='number'?v.toFixed(6):v).join(',')
function csv(name){
 const [head,...rows]=fs.readFileSync('../round-4/'+name+'.csv','utf8').trim().split(/\r?\n/)
 return rows.map(row=>Object.fromEntries(row.split(',').map((v,i)=>[head.split(',')[i],v])))
}
;(async()=>{
 const file=master+'assets/Livingston.glb'
 assert.equal(hash(file),'95fcadf882cd198bf98718c92e4d79c800131e8dad7d67a9c332fd499fa06eac')
 const doc=await new NodeIO().registerExtensions(ALL_EXTENSIONS).read(file)
 const ground=[]
 for(const n of doc.getRoot().listNodes()){
  if(!n.getMesh()||!/^(Terrain|Paths|Streets) /.test(n.getName())||n.getName().includes("Datum"))continue
  for(const p of n.getMesh().listPrimitives()){
   const g=new T.BufferGeometry().setAttribute('position',new T.BufferAttribute(p.getAttribute('POSITION').getArray(),3))
   g.setIndex(new T.BufferAttribute(p.getIndices().getArray(),1))
   const m=new T.Mesh(g,new T.MeshBasicMaterial({side:T.DoubleSide}));m.name=n.getName()
   m.matrixWorld.fromArray(n.getWorldMatrix());ground.push(m)
  }
 }
 function shoot(E,N){
  const hit=new T.Raycaster(new T.Vector3(E-155235,6,187849-N),new T.Vector3(0,-1,0)).intersectObjects(ground,false)[0]
  assert(hit,JSON.stringify({E,N}));return [hit.point.y+35,hit.object.name]
 }
 console.log(hash(file))
 fs.writeFileSync("feet.csv",["name,x,d,E,N,base_H,existing_H,mesh",...JSON.parse(fs.readFileSync(".work/feet.json")).map(p=>fmt([...p,...shoot(p[3],p[4])]))].join("\n")+"\n")
 const checked=['name,x,d,E,N,sill_H,tested_H,ground_minus_target_mm,mesh']
 for(const key of ['stations','approach','grade']){
  const records=csv(key),e=[]
  for(const p of records){
   const [h,mesh]=shoot(+p.E,+p.N),offset=(h-p.target_H)*1000
   if(key==='stations')assert(mesh.startsWith('Paths / Student Center')&&Math.abs(offset)<.01)
   if(key==='grade'&&/pier|passage/.test(p.name))assert(mesh.startsWith('Paths / Student Center'))
   e.push(Math.abs(offset))
   checked.push(fmt([p.name,p.x,p.d,p.E,p.N,p.target_H,h,offset,mesh]))
  }
  console.log(key,records.length,'max abs delta mm',Math.max(...e))
 }
 fs.writeFileSync('contacts.csv',checked.join('\n')+'\n')
 let rows=['name,axis,outward_m,U,V,E,N,trial_H,nearest_class2_m,nearest_class2_H,master_H,sill_minus_ground_mm,mesh,confidence,status']
 for(const p of JSON.parse(fs.readFileSync('.work/trials.json'))){
  const [z,m]=shoot(p[5],p[6])
  rows.push(fmt([...p,z,(p[7]-z)*1000,m,'low',p[0].startsWith('crossing')?'retained':'provisional H']))
  if(p[1]==='center'&&p[2]===0)console.log(rows.at(-1))
 }
 fs.writeFileSync('stations.csv',rows.join('\n')+'\n')
 rows=['feature,order,U,V,E,N,proposed_H,confidence,master_H,proposed_minus_master_mm,mesh']
 for(const p of JSON.parse(fs.readFileSync('.work/plan.json'))){
  const [z,m]=shoot(p[4],p[5])
  if(p[6]===null)p[6]=z;rows.push(fmt([...p,z,(p[6]-z)*1000,m]))
 }
 fs.writeFileSync('patio.csv',rows.join('\n')+'\n')
 rows=['name,axis,outward_m,U,V,E,N,proposed_H,master_H,proposed_minus_master_mm,mesh,confidence']
 const apron=JSON.parse(fs.readFileSync('.work/apron.json'))
 for(const p of apron){
  const [z,m]=shoot(p[5],p[6])
  const tie=apron.find(q=>q[0]===p[0]&&q[1]===p[1]&&q[2]===2.5)
  const target=p[7]+(shoot(tie[5],tie[6])[0]-p[7])*Math.max(0,(p[2]-.1)/2.4)
  rows.push(fmt([...p.slice(0,7),target,z,(target-z)*1000,m,'existing check only']))
 }
 fs.writeFileSync('apron.csv',rows.join('\n')+'\n')
})()
