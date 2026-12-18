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
 const pose=JSON.parse(fs.readFileSync('../modeling/tillett-hall/round-4/tower-fit/previews/TowerAngle.json'))
 await p.setViewportSize({width:pose.width,height:pose.height})
 const book=JSON.parse(fs.readFileSync('../campus-map/public/places.json'))
 assert.deepEqual(book.TILLETT.approach[0].slice(1),[pose.eye,pose.target,pose.fov])
 const old=process.argv.includes('--before')
 if(old){
  book.TILLETT.views.push(...book.TILLETT.approach)
  await p.route('**/places.json*',r=>r.fulfill({json:book}))
 }
 await p.goto('http://127.0.0.1:4177/'+(old?'?v=carr':'')+'#TILLETT/6')
 const wait=i=>p.waitForSelector('#scene[data-ready='+(old?'carr':'tillett')+'][data-place=TILLETT][data-busy="false"][data-shot="'+i+'"]')
 const snap=async n=>{await p.screenshot({path:'previews/'+n+'.jpg',quality:95});console.log(n)}
 await wait(6)
 const angle=old?'Before':'TowerAngle'
 const style=await p.addStyleTag({content:'body > :not(#scene) { visibility:hidden !important }'})
 await snap(angle)
 await style.evaluate(node=>node.remove())
 console.log(angle)
 if(!old && !process.argv.includes("--only")){
  await p.setViewportSize({width:1280,height:832})
  for(const [i,k] of [[7,'columns'],[8,'carr'],[9,'left'],[10,'right'],[11,'beds'],[12,'plan'],[13,'reverse']]){
   await p.selectOption('#shot',String(i));await wait(i);await snap(k)
   if(i===8)assert.equal(await p.isVisible('#note'),true)
  }
  await p.click('#walk');await p.waitForSelector('#scene[data-mode=walk]')
  const eye=(await p.getAttribute('#scene','data-eye')).split(',').map(Number)
  assert(Math.abs(eye[1]-3.081)<.035)
  await p.keyboard.down('w');await p.waitForTimeout(1400);await p.keyboard.up('w')
  assert.notDeepEqual(eye,(await p.getAttribute('#scene','data-eye')).split(',').map(Number))
  await p.keyboard.press('Escape')
  await p.fill('#search','Tillett Towers walk');await p.keyboard.press('Enter');await wait(6)
  await p.click('#layers');await p.uncheck('#trees');await p.click('#layers');await snap('bare')
  await p.click('#layers');await p.check('#trees');await p.click('#layers');await snap('approach')
  await p.setViewportSize({width:400,height:840});await p.selectOption('#shot','7');await wait(7);await snap('phone')
 }
 assert.deepEqual(errors,[])
 }finally{await b.close()}
})().catch(e=>{console.error(e.stack.slice(0,500));process.exitCode=1})
