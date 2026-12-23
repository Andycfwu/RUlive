const {browser,open,settle,origin,sha}=require('./check.cjs'),fs=require('fs'),assert=require('assert')
;(async()=>{
 const b=await browser()
 try{
 const tour=require('./proof/tour.json')
 assert(tour.sha===sha&&tour.finished&&require('./proof/gallery.json').sha===sha)
 for(const w of [1280,390]){
  const results=require('./proof/test-'+w+'.json')
  assert(results.length===5&&results.every(({s})=>s.hash===sha&&!s.errors.length))
  const p=await open(b,w)
  await p.goto(origin+'compare/')
  for(const key of ['entry','arrival','patio','side','pair']){
   await p.click('[data-key="'+key+'"]')
   await p.waitForFunction(k=>document.querySelector('[data-key="'+k+'"]').ariaPressed==='true'&&[...document.querySelectorAll('article img')].every(x=>x.naturalWidth===1344),key)
   assert.equal(await p.locator('article img').count(),key==='pair'?10:5)
   assert(await p.evaluate(()=>document.body.scrollWidth<=innerWidth))
   if(key==='entry'||key==='pair')await p.screenshot({path:'proof/gallery-'+w+'-'+key+'.jpg',quality:90,fullPage:key==='entry'})
  }
  await p.locator('article button').first().click()
  assert(await p.locator('dialog').isVisible())
  await p.keyboard.press('Escape')
  await p.locator('article a').nth(3).click()
  assert.equal((await settle(p)).selected,'8320')
  await p.close()
 }
 const p=await open(b)
 await p.goto('file://'+__dirname+'/compare/index.html')
 await p.waitForFunction(()=>document.querySelectorAll('article img').length===5&&[...document.querySelectorAll('article img')].every(x=>x.naturalWidth>0))
 await p.goto(origin+'?campus=livingston&building=4160&view=eye&shot=2')
 const s=await settle(p)
 assert(!s.study&&s.liveHashes.some(([id,h])=>id==='building:4160'&&h.startsWith('ddbaf580')))
 console.log('Original Livingston',await p.evaluate(()=>[...performance.getEntriesByType('resource'),...performance.getEntriesByType('navigation')].reduce((n,r)=>n+r.transferSize,0)))
 console.log('Gallery and comparison checks passed',sha)
 }finally{await b.close()}
})()
