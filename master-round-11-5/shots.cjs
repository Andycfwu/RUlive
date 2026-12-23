const {browser,settle,open,origin,sha}=require('./check.cjs'),fs=require('fs'),assert=require('assert')
async function build(b){
 const p=await open(b,1344),result={}
 await p.setViewportSize({width:1344,height:840})
 await p.goto(origin+'?campus=busch&building=3834&view=eye&shot=17&study=1')
 await settle(p)
 for(const id of ['3834','3133','6290','8320','4160']){
  await p.click('[data-center="'+id+'"]');await settle(p)
  let pos
  for(const [name,index] of [['entry',1],['before',-1],['arrival',0],['patio',2],['side',3]]){
   if(index<0)await p.keyboard.press('b')
   else await p.click('[data-shot="'+index+'"]')
   await p.waitForTimeout(160)
   const s=await settle(p)
   assert.equal(s.selected,id);assert.equal(s.mode,'eye');assert.equal(s.baseline,index===-1)
   if(index!==-1)assert(s.drawn.some(([k,lod])=>k==='building:'+id&&lod===2))
   if(index===1)pos=s.position
   if(index===-1)assert.deepStrictEqual(pos,s.position)
   result[id+'-'+name]={position:s.position,shot:s.shot,href:p.url()}
   console.log(id,name,s.shot)
   await p.evaluate(()=>document.querySelectorAll("body > :not(canvas)").forEach(e=>e.style.visibility="hidden"))
   await p.screenshot({path:'compare/'+id+'-'+name+'.jpg',quality:91})
   await p.evaluate(()=>document.querySelectorAll("body > :not(canvas)").forEach(e=>e.style.visibility=""))
   if(index===-1){await p.keyboard.press('b');await settle(p)}
  }
  await p.click('[data-shot="1"]');await settle(p)
 }
 fs.writeFileSync('proof/gallery.json',JSON.stringify({sha,result},null,2))
}
;(async()=>{const b=await browser();try{await build(b)}finally{await b.close()}})()
