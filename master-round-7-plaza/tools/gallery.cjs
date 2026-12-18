const {chromium}=require('../../master-round-5/node_modules/playwright-core'),assert=require('node:assert/strict'),path=require('path')
process.chdir(path.join(__dirname,'..'))
;(async()=>{
 const b=await chromium.launch({executablePath:process.env.HOME+'/Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell'})
 try{
 const p=await b.newPage({viewport:{width:1200,height:760},offline:true})
 await p.goto('file://'+process.cwd()+'/Compare.html')
 for(const w of [1200,390]){
  await p.setViewportSize({width:w,height:820})
  for(const k of ['field','square','shade','paths','avenue','crossing','tables','lawn','bowl']){
   await p.click('[data-k="'+k+'"]')
   await p.waitForSelector('[data-k="'+k+'"][aria-pressed=true]')
   await p.evaluate(()=>Promise.all([...document.images].map(i=>i.decode())))
   assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
   assert.equal(await p.getAttribute('#open','href'),'Livingston.html#'+k)
   for(const [id,v] of [['old',100],['new',0],['both',50]]){
    await p.click('#'+id);assert.equal(await p.inputValue('input'),String(v))
   }
  }
  await p.screenshot({path:'build/compare'+w+'.jpg'})
  console.log('9 tabs and all photos / controls OK at',w)
 }
 }finally{await b.close()}
})()
