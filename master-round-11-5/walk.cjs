const {browser,open,origin,sha,settle,manifest}=require('./check.cjs'),fs=require('fs'),assert=require('assert')
async function test(b){
 const p=await open(b),summary={sha,stairs:[],barriers:{},motion:[]}
 await p.goto(origin+'?building=8320&view=eye&shot=15&study=1');await settle(p)
 for(const deg of [24,40])for(const sign of [1,-1]){
  const phi=deg*Math.PI/180,r=sign===1?4.2:10.7,heading=Math.PI/2-phi+(sign===1?0:Math.PI)
  const E=155338.76+r*Math.cos(phi),N=183311.145+r*Math.sin(phi)
  await p.evaluate(args=>RUN.walkAt(...args),[E,N,heading])
  const a=await settle(p)
  assert(Math.hypot(a.position[0]+155235-E,187849-a.position[2]-N)<.05)
  await p.evaluate(()=>RUN.resetFrames())
  await p.keyboard.down('w')
  try{
   await p.waitForFunction(([x,y,z])=>{const s=RUN.snapshot();return s.blocked||Math.hypot(s.position[0]-x,s.position[2]-z)>=6.24},a.position,{timeout:18000})
  }finally{await p.keyboard.up('w')}
  const t=await settle(p),move={deg,sign,blocked:t.blocked,from:a.position,to:t.position,delta:t.position[1]-a.position[1],timing:t.timing}
  console.log('lane',deg,sign,t.blocked,move.delta,t.timing)
  summary.stairs.push(move)
 }
 for(const id of ['8320','3133','6290','4160','3834']){
  await p.click('[data-center="'+id+'"]');await p.click('[data-shot="1"]')
  const s=await settle(p)
  const bodies=manifest.assets.filter(x=>x.id.startsWith('site:r11:'+id+':')).flatMap(x=>x.qa.collisions)
  const probes=bodies.map(x=>[155235+x.ring[0][0],187849-x.ring[0][1]])
  const checks=await p.evaluate(pts=>pts.map(([e,n])=>RUN.probe(e,n)),probes)
  summary.barriers[id]=checks.map((v,i)=>[bodies[i].id,v?.hit,v?.H])
  console.log(id,'barriers',checks.filter(x=>x?.hit==='KIT').length,'/',probes.length)
  await p.evaluate(()=>RUN.resetFrames())
  await p.keyboard.down('s');await p.waitForTimeout(1400);await p.keyboard.up('s')
  await p.keyboard.down('w');await p.waitForTimeout(1300);await p.keyboard.up('w')
  const t=await settle(p)
  console.log(id,'motion',t.timing,t.blocked)
  summary.motion.push({id,timing:t.timing,blocked:t.blocked})
  fs.writeFileSync('proof/walk-test.json',JSON.stringify(summary,null,2))
 }
}
;(async()=>{const b=await browser();try{await test(b)}finally{await b.close()}})()
