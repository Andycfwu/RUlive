const {chromium}=require('../../../apartments-b/.work/node_modules/playwright-core')
const {pathToFileURL}=require('node:url')
;(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHROME})
 try{
  const p=await b.newPage()
  await p.goto(pathToFileURL('previews/index.html').href)
  const seen=new Set()
  for(const width of [1320,390]){
   await p.setViewportSize({width,height:845})
   const check=async()=>{
    const u=await p.evaluate(async()=>{const i=document.querySelector('img');await i.decode();if(document.documentElement.scrollWidth>innerWidth)throw Error('overflow');return i.src})
    seen.add(u)
   }
   for(let i=0;i<await p.locator('option').count();i++){
    await check()
    if(await p.isEnabled('#block')){await p.click('#block');await check();await p.click('#detail')}
    await p.click('#next')
   }
  }
  console.log(seen.size,'images, desktop and mobile')
 }finally{await b.close()}
})()
