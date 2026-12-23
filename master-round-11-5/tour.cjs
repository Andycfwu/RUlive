const {browser,open,settle,origin,manifest,sha}=require('./check.cjs')
const fs=require('fs'), assert=require('assert'), owners=Object.fromEntries(require('../modeling/round-11/assignments.json').map(x=>[x.id,x.packet]))
const {routes}=require(owners.QA+'/runs/pins-aghxwpt5/stations.json')
const levels={'LeafBank1':22.590,'LeafBank2':22.590,'west-pair':33.626,'west-leaf':33.548,'south-pair':33.756,'DSC-Pair':27.098,'DSC-Porch':27.338,'DSC-Leaf':27.048}
const result={sha,tests:[],supports:{},doors:{}}
const steps=fs.readFileSync(owners.GEO+'/checks/8320-stairs.csv','utf8').trim().split('\n').slice(1).map(s=>s.split(',').map(Number))
const write=()=>fs.writeFileSync('proof/tour.json',JSON.stringify(result,null,1))
async function run(b){
 const p=await open(b)
 await p.goto(origin+'?campus=busch&building=3834&view=eye&shot=17&study=1')
 await settle(p)
 async function record(label,screen=false){
  await p.waitForTimeout(180)
  const s=await settle(p)
  const {selected:id,mode,shot,cuts,position,siteBodies,blocked,baseline,liveHashes}=s
  const detail=liveHashes.filter(([k])=>k==='building:'+id||k.startsWith('site:r11:'))
  console.log(label,id,mode,shot,detail.length,cuts.length,siteBodies,blocked)
  result.tests.push({label,id,mode,shot,cuts,siteBodies,position,blocked,baseline,detail})
  if(screen)await p.screenshot({path:'proof/'+id+'-'+label+'.jpg',quality:85})
  write()
  if(mode==='plan')assert(!cuts.length&&!siteBodies)
  else if(['3133','6290','8320'].includes(id)){
   assert.equal(detail.length,4);assert(cuts.length&&siteBodies)
   for(const [k,h] of detail)assert(manifest.assets.some(a=>a.id===k&&a.sha256===h&&a.lod===2))
  }
  return s
 }
 async function sample(k,points){
  const samples=await p.evaluate(pts=>pts.map(([e,n])=>RUN.probe(e,n)),points)
  let gap=0
  samples.forEach((s,i)=>{if(s&&samples[i-1])gap=Math.max(gap,Math.abs(s.H-samples[i-1].H))})
  const data={n:points.length,missing:samples.filter(x=>!x).length,hits:samples.filter(x=>x?.hit).length,gap,first:samples[0],last:samples.at(-1)}
  console.log(k,data.n,data.missing,data.hits,gap)
  result.supports[k]=data;write();return samples
 }
 for(const [id,pkt] of [['3834'],['3133','CASC'],['6290','CSC'],['8320','DSC'],['4160'],['3834']]){
  await p.click('[data-center="'+id+'"]')
  await p.click('[data-shot="1"]')
  const s=await record('entry')
  assert.equal(s.selected,id)
  assert(!s.baseline)
  if(pkt){
   for(const d of require(owners[pkt]+'/out/'+id+'/contacts.json')){
    const name=Object.keys(levels).find(k=>d.id.endsWith(k))
    if(!name)continue
    const probes=await sample(d.id,d.pointsENH)
    const offsets=probes.filter(Boolean).map(v=>Math.round((v.H-levels[name])*1000))
    result.doors[d.id]=[Math.min(...offsets),Math.max(...offsets)]
   }
   if(id==='8320'){
    const pts=routes[id].flatMap(([x,y],i,a)=>{
     if(!i)return [[x,y]]
     const [X,Y]=a[i-1],n=Math.ceil(Math.hypot(X-x,Y-y)/.1)
     return Array.from({length:n},(_,j)=>[X+(x-X)*(j+1)/n,Y+(y-Y)*(j+1)/n])
    })
    await sample('north',pts)
   }
  }
  for(const k of [0,2,3]){
   await p.click('[data-shot="'+k+'"]')
   await record(['arrival','','patio','side'][k],true)
  }
  if(id==='8320'){
   const pts=Array.from({length:441},(_,i)=>[155346.26338+(i%21-10)*.05,183319.53229+(Math.floor(i/21)-10)*.05])
   const grid=await sample('grid',pts)
   result.center=grid[220]
   assert(grid.every(Boolean))
   for(const deg of [24,40]){
    const xy=steps.filter(a=>a[0]===deg&&a[1]>=4&&a[1]<=10.85).map(a=>a.slice(2,4))
    assert(xy.length)
    await sample('out-'+deg,xy)
    await p.selectOption('#angle','16')
    await record('upper',true)
    await sample('in-'+deg,xy.reverse())
   }
  }
  if(pkt){
   await p.click('#plan');await record('plan',true)
   await p.click('[data-shot="1"]');await record('return')
  }
  if(id==='4160'){
   await p.click('#path');const t=await record('no-bridge');assert(!t.bridge)
   await p.click('#path');assert((await record('bridge')).bridge)
  }
  await p.click('[data-shot="1"]');await settle(p)
 }
 result.finished=true;write()
}
;(async()=>{const b=await browser();try{await run(b)}finally{await b.close()}})()
