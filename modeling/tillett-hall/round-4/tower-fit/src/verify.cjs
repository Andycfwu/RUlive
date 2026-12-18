const path=require('path'),assert=require('node:assert/strict')
const {chromium}=require(path.resolve('../../../../master-round-5/node_modules/playwright-core'))
;(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHROME||process.env.HOME+'/Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell'})
 try{
 const p=await b.newPage({offline:true})
 await p.goto(require('url').pathToFileURL(path.resolve('previews/index.html')).href)
 const sizes=await p.evaluate(()=>Array.from(document.images,i=>[i.naturalWidth,i.naturalHeight]))
 assert.equal(sizes.length,14)
 assert(sizes.slice(3,13).every(([w,h])=>w===1024&&h===640))
 assert(sizes.every(([w,h])=>w>0&&h>0))
 assert(sizes.slice(0,3).every(([w,h])=>w===2304&&h===1338))
 for(const [i,k] of ['Before','Bare','TowerAngle'].entries()){
  await p.locator('button').nth(i).click()
  assert.equal(await p.locator('.main:visible img').getAttribute('src'),k+'.jpg')
 }
 for(const width of [1350,390]){
 await p.setViewportSize({width,height:900})
 assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
 }
 console.log('Gallery OK',sizes.length)
 assert.deepEqual(require('../overlaps.json')['4146'].broad_overlaps,[])
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
