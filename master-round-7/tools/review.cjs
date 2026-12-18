const {chromium}=require('../../master-round-5/node_modules/playwright-core'),fs=require('fs'),path=require('path'),assert=require('assert')
process.chdir(path.join(__dirname,'..'))
;(async()=>{
 const b=await chromium.launch({executablePath:process.env.HOME+'/Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell',args:['--enable-unsafe-swiftshader','--no-sandbox','--use-angle=swiftshader']})
 try{
 const p=await b.newPage({viewport:{width:1100,height:690},offline:true})
 p.on('pageerror',e=>console.log('error',e.message.slice(0,180)))
 p.on('console',m=>{if(m.type()==='error')console.log(m.text().slice(0,180))})
 await p.goto('file://'+process.cwd()+'/Livingston.html')
 const wait=(k,mode=true)=>p.waitForSelector('canvas[data-camera="'+k+'"][data-expanded="'+mode+'"]',{state:'attached',timeout:24000})
 await wait('patio')
 await p.screenshot({path:'previews/review.jpg',quality:90})
 for(const key of Object.keys(JSON.parse(fs.readFileSync('build/cameras.json')))){
  await p.selectOption('#pick',key,{force:true});await wait(key)
  await p.evaluate(()=>document.body.classList.add('hide'))
  if(key==='patio')await p.addStyleTag({content:'.hide > :not(canvas){visibility:hidden!important}'})
  await p.screenshot({path:'previews/'+key+'.jpg',quality:91})
  if(['forecourt','patio','library','commons','clubcourt'].includes(key)){
   await p.evaluate(()=>document.querySelector('#before').click());await wait(key,false)
   await p.screenshot({path:'previews/'+key+'-before.jpg',quality:88})
   await p.evaluate(()=>document.querySelector('#after').click());await wait(key)
  }
  console.log(key)
 }
 await p.evaluate(()=>document.body.classList.remove('hide'));await p.setViewportSize({width:390,height:844})
 await p.selectOption('#pick','patio');await wait('patio')
 await p.screenshot({path:'previews/mobile.jpg'})
 await p.click('#relief');await p.click('#bounds');await p.click('#bridge')
 await p.selectOption('#pick','east');await wait('east')
 assert.equal(await p.getAttribute('#bridge','aria-pressed'),'true')
 console.log('mobile + controls OK')
 } finally{await b.close()}
})().catch(e=>{console.error(e.message.slice(0,330));process.exitCode=1})
