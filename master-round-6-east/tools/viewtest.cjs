const path=require('path'),fs=require('fs'),{pathToFileURL}=require('url')
process.chdir(path.join(__dirname,'..'))
const {chromium}=require('../'+'../master-round-5/node_modules/playwright-core')
;(async()=>{
const browser=await chromium.launch({executablePath:process.env.HOME+'/Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell',args:['--enable-unsafe-swiftshader','--no-sandbox','--use-angle=swiftshader']})
try{
const p=await browser.newPage({viewport:{width:1280,height:780},offline:true})
p.on('pageerror',e=>console.log('error',e.message.slice(0,180)))
p.on('console',m=>{if(m.type()==='error')console.log(m.text().slice(0,180))})
await p.goto(pathToFileURL(path.resolve('Livingston.html')).href,{timeout:90000})
await p.waitForFunction(()=>document.querySelector('canvas').dataset.camera||!document.getElementById('loading').textContent.includes('Loading'),null,{timeout:60000})
if(!await p.locator('#loading').isHidden())throw Error(await p.locator('#loading').innerText())
const capture=async k=>{await p.screenshot({path:'previews/'+k+'.jpg',quality:90});console.log(k)}
const move=async k=>{await p.selectOption('#pick',k);await p.waitForSelector('canvas[data-camera="'+k+'"]',{state:'attached'})}
for(const k of process.env.DRAFTS==='1'?[]:await p.locator('#pick option').evaluateAll(ns=>ns.map(o=>o.value))){
 await move(k);await capture(k)
 if(['east','lucy','carr','neck'].includes(k)){
 await p.click('#before');await p.waitForSelector('canvas[data-expanded=false]',{state:'attached'})
 await capture(k+'-before')
 await p.click('#after');await p.waitForSelector('canvas[data-expanded=true]',{state:'attached'})
 }}
await move('east');await p.click('#drafts')
await p.waitForFunction(()=>document.querySelectorAll('#loaded button').length===2&&!document.querySelector('#drafts').disabled)
await capture('drafts');await p.click('#drafts')
await move('carr')
await p.click('#relief')
await p.mouse.click(640,390)
await p.waitForFunction(()=>document.querySelector('#meter').textContent.includes('NAVD88'))
await capture('contours')
await p.click('#bounds')
await p.click('#bounds')
await p.click('#relief')
for(const [slug,key] of [['carr-library','carr'],['lucy-stone-hall','lucy']]){
 const file=process.env.DRAFTS==='1'?'build/'+key+'.glb':'../modeling/'+slug+'/round-1/model.glb'
 if(!fs.existsSync(file))continue
 await p.setInputFiles('#files',file)
 await p.waitForSelector('#loaded button',{timeout:8000})
 await p.click('#bounds');await move(key);await capture('temporary-'+key)
 await p.click('#loaded button');await p.click('#bounds')
}
await p.setViewportSize({width:390,height:844});await move('east');await capture('phone');await move('lucy');await capture('phone-lucy');await move('dining')
await p.click('#next');await p.waitForSelector('canvas[data-camera=beck]');await p.click('#reset')
if(await p.evaluate(()=>document.documentElement.scrollWidth>390))throw Error('overflow')
}finally{await browser.close()}
})().catch(e=>{console.error(e.message.slice(0,330));process.exitCode=1})
