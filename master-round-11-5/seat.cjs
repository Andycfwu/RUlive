const {browser,open,origin,sha,settle,manifest}=require('./check.cjs'),fs=require('fs'),assert=require('assert')
const kit=require('../modeling/round-11/assignments.json').find(x=>x.id==='KIT').packet
async function run(b){
 const p=await open(b),groups=[]
 for(const id of ['3133','6290','8320']){
  await p.goto(origin+'?building='+id+'&view=eye&shot=2&study=1')
  const s=await settle(p)
  const items=require(kit+'/out/'+id+'/placements.json')
  for(const item of items){
   assert(s.liveHashes.some(([a,h])=>a===item.assetId&&manifest.assets.some(m=>m.id===a&&m.sha256===h)))
   const vals=await p.evaluate(pts=>pts.map(([e,n])=>RUN.probe(e,n)),item.supportENH)
   const diff=vals.map((v,i)=>v?Math.abs(item.supportENH[i][2]-v.H):Infinity)
   groups.push({id:item.id,kind:item.kind,contacts:vals.length,missing:vals.filter(x=>!x).length,maxErrorMM:Math.max(...diff)*1000,layers:[...new Set(vals.map(o=>o?.name))]})
  }
  console.log(id,items.length)
 }
 console.log(groups.length,groups.reduce((n,g)=>n+g.contacts,0),groups.filter(x=>x.missing).length,Math.max(...groups.map(x=>x.maxErrorMM)))
 fs.writeFileSync('proof/seats.json',JSON.stringify({sha,groups},null,2))
}
;(async()=>{const b=await browser();try{await run(b)}finally{await b.close()}})()
