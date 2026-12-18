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
 if(process.argv.includes('--before')){
  // Supply only the comparison cameras to the older release in this private tab.
  const data=JSON.parse(fs.readFileSync('../campus-map/public/places.json'))
  data.CARR.views.push(...data.CARR.approach)
  await p.route('**/places.json*',r=>r.fulfill({json:data}))
  await p.goto('http://127.0.0.1:4177/?v=beck#CARR/4')
  for(const [k,name] of [[4,'entry'],[7,'dining'],[13,'paving'],[15,'hedge']]){
   if(k!==4)await p.selectOption('#shot',String(k))
   await p.waitForSelector('#scene[data-ready=beck][data-place=CARR][data-busy="false"][data-shot="'+k+'"]')
   await p.screenshot({path:'previews/before-'+name+'.jpg',quality:94})
   console.log('before',name)
  }
  assert.deepEqual(errors,[])
  return
 }
 await p.goto('http://127.0.0.1:4177/#CARR/4')
 const wait=sel=>p.waitForSelector('#scene[data-ready=carr][data-place=CARR][data-busy="false"]'+sel,{state:'attached'})
 const snap=async n=>{await p.screenshot({path:'previews/'+n+'.jpg',quality:95});console.log(n)}
 await wait('[data-shot="4"]')
 const shots={4:'entry',5:'locker',6:'door',7:'dining',8:'tables',9:'tillett',10:'bench',11:'sculpture',12:'aerial',13:'paving',14:'exit',15:'hedge',16:'evergreens'}
 for(const i of [4,15,16,7,6,11,5,10,9,8,13,12,14]){
  if(i!==4)await p.selectOption('#shot',String(i))
  await wait('[data-shot="'+i+'"]')
  assert.equal(await p.locator('#solo').getAttribute('aria-pressed'),'false')
  await snap(shots[i])
 }
 for(const i of [6,8]){
  await p.selectOption('#shot',String(i));await wait('[data-shot="'+i+'"]')
  await p.click('#walk');await wait('[data-mode=walk]')
  const eye=(await p.getAttribute('#scene','data-eye')).split(',').map(Number)
  const start=JSON.parse(fs.readFileSync('../campus-map/public/places.json')).CARR.approach[i-4][1]
  console.log('On arcade',eye)
  assert.ok(Math.hypot(eye[0]-start[0],eye[2]-start[2])<.01 && Math.abs(eye[1]-2.33)<.018)
  await p.keyboard.press('Escape');await wait('[data-mode=orbit]')
 }
 await p.fill('#search','Carr entrance');await p.keyboard.press('Enter');await wait('[data-shot="4"]')
 await p.click('#walk');await wait('[data-mode=walk]')
 await p.keyboard.down('w');await p.waitForTimeout(700);await p.keyboard.up('w')
 await p.keyboard.press('Escape');await wait('[data-mode=orbit]')
 await p.click('#dusk');await p.waitForSelector('#dusk[aria-pressed=true]');await snap('evening')
 await p.click('#dusk');await p.click('#layers')
 await p.uncheck('#trees');await p.check('#contours')
 await p.click('#layers');await snap('contours')
 await p.click('#layers');await p.check('#trees');await p.uncheck('#contours');await p.click('#layers')
 await p.setViewportSize({width:400,height:840})
 await p.selectOption('#shot','5');await wait('[data-shot="5"]');await p.selectOption('#shot','4');await wait('[data-shot="4"]');await snap('mobile')
 assert.deepEqual(errors,[])
 }finally{await b.close()}
})().catch(e=>{console.error(e.stack.slice(0,500));process.exitCode=1})
