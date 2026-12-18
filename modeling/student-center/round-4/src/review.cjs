const {chromium}=require('../../../../master-round-4/node_modules/playwright-core')
const fs=require('fs'),assert=require('node:assert')
;(async()=>{
 const b=await chromium.launch({...(process.env.CHROME?{executablePath:process.env.CHROME}:{channel:'chrome'}),args:['--enable-unsafe-swiftshader']})
 try{
 const p=await b.newPage({offline:true})
 const errors=[];p.on('pageerror',e=>errors.push(e.message))
 for(const width of [1440,390]){
  await p.setViewportSize({width,height:900})
  await p.goto(require('url').pathToFileURL(require('path').resolve('previews/index.html')).href)
  const count=await p.locator('button').count()
  let trials=0
  for(let i=0;i<count;i++){
   await p.locator('button').nth(i).click()
   for(const opt of ['','proposed-']){
    if(opt && await p.locator('option').nth(1).isDisabled())continue
    await p.selectOption('select',opt)
    await p.evaluate(async()=>{await Promise.all([...document.images].map(im=>im.decode()))})
    const valid=await p.evaluate(()=>document.images[0].naturalWidth===document.images[1].naturalWidth&&document.images[0].naturalHeight===document.images[1].naturalHeight&&document.documentElement.scrollWidth<=innerWidth)
    assert(valid)
    trials++
   }
  }
  console.log('width',width,'cameras',count,'view pairs',trials)
 }
 assert.deepEqual(errors,[])
 }finally{await b.close()}
})()
