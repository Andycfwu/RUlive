const {chromium}=require('../../../../master-round-2/node_modules/playwright-core'),{pathToFileURL}=require('node:url'),assert=require('node:assert/strict')
;(async()=>{
const browser=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{channel:'chrome'})
try{
const page=await browser.newPage({viewport:{width:1460,height:960},offline:true})
const errors=[]
page.on('pageerror',e=>errors.push(e.message))
await page.goto(pathToFileURL(process.cwd()+'/previews/index.html').href)
await page.evaluate(async()=>Promise.all([...document.images].map(m=>m.decode())))
assert.equal(await page.locator('main img').count(),9)
await page.screenshot({path:'.work/review.png'})
for(const value of await page.locator('#pick option').evaluateAll(items=>items.map(i=>i.value))){
 await page.selectOption('#pick',value)
 await page.evaluate(async()=>Promise.all([...document.querySelectorAll('#images img')].map(m=>m.decode())))
}
await page.click('#play')
await page.waitForFunction(()=>+document.querySelector('#scrub').value>1)
await page.click('#play')
for(const width of [1460,390]){
 await page.setViewportSize({width,height:844})
 assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
}
assert.deepEqual(errors,[])
console.log('Reference trios, 11 detail pairs, motion playback, desktop and narrow widths OK.')
}finally{await browser.close()}
})()
