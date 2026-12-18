const {chromium}=require('../../master-round-5/node_modules/playwright-core'),assert=require('node:assert/strict'),fs=require('node:fs')
process.chdir(__dirname+'/..')
;(async()=>{
 const cache=process.env.HOME+'/Library/Caches/ms-playwright'
 const shells=fs.existsSync(cache)?fs.readdirSync(cache).filter(n=>n.startsWith('chromium_headless_shell-')).sort().reverse():[]
 const exec=process.env.CHROME||shells.map(n=>cache+'/'+n+'/chrome-headless-shell-mac-arm64/chrome-headless-shell').find(f=>fs.existsSync(f))||chromium.executablePath()
 const b=await chromium.launch({executablePath:fs.existsSync(exec)?exec:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',args:['--enable-unsafe-swiftshader','--no-sandbox','--use-angle=swiftshader']})
 const errors=[]
 try{
 const p=await b.newPage({viewport:{width:1280,height:888},reducedMotion:'reduce'})
 p.setDefaultTimeout(70000)
 p.on('pageerror',e=>{console.log(e.stack?.slice(0,500));errors.push(e.message)})
 p.on('console',m=>{if(m.type()==='error')errors.push(m.text().slice(0,260));if(m.type()==='error'||m.type()==='warning')console.log(m.text().slice(0,160))})
 await p.setViewportSize({width:1500,height:945})
 const book=JSON.parse(fs.readFileSync('../campus-map/public/places.json'))
 const old=process.argv.includes('--before')
 if(old){
  book.LSH.views.push(...book.LSH.approach)
  await p.route('**/places.json*',r=>r.fulfill({json:book}))
 }
 await p.goto('http://127.0.0.1:4177/'+(old?'?v=tillett':'?v=lucy')+'#LSH/5')
 const wait=i=>p.waitForSelector('#scene[data-ready='+(old?'tillett':'lucy')+'][data-place=LSH][data-busy="false"][data-shot="'+i+'"]')
 const snap=async n=>{await p.screenshot({path:'previews/'+n+'.jpg',quality:95});console.log(n)}
 await wait(5)
 const angle=old?'Before':'Circle'
 const style=await p.addStyleTag({content:'body > :not(#scene) { visibility:hidden !important }'})
 await snap(angle)
 await style.evaluate(node=>node.remove())
 console.log(angle)
 if(!old && !process.argv.includes("--only")){
  await p.setViewportSize({width:1280,height:832})
  for(const [i,k] of ['west','main','covered','classrooms','passage','tables','small','recess','fork','overhead','south','east','steps','signed','aerial','wing','court'].map((k,j)=>[j<15?j+6:j-14,k])){
   await p.selectOption('#shot',String(i));await wait(i);await snap(k)
  }
  await p.selectOption('#shot','6');await wait(6)
  await p.click('#walk');await p.waitForSelector('#scene[data-mode=walk]')
  const eye=(await p.getAttribute('#scene','data-eye')).split(',').map(Number)
  assert(Math.abs(eye[1]-3.04)<.08)
  await p.keyboard.down('w');await p.waitForTimeout(1400);await p.keyboard.up('w')
  assert.notDeepEqual(eye,(await p.getAttribute('#scene','data-eye')).split(',').map(Number))
  await p.keyboard.press('Escape')
  await p.fill('#search','Lucy Stone Tillett circle');await p.keyboard.press('Enter');await wait(5)
  await p.click('#layers');await p.uncheck('#trees');await p.click('#layers');await snap('bare')
  await p.click('#layers');await p.check('#trees');await p.click('#layers');await snap('approach')
  await p.setViewportSize({width:400,height:840});await p.selectOption('#shot','7');await wait(7);await snap('phone')
 }
 assert.deepEqual(errors,[])
 }finally{await b.close()}
})().catch(e=>{console.error(e.stack.slice(0,500));process.exitCode=1})
