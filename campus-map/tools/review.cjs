const {chromium}=require('../../master-round-5/node_modules/playwright-core'),assert=require('node:assert/strict'),fs=require('node:fs')
process.chdir(__dirname+'/..')
;(async()=>{
 const cache=process.env.HOME+'/Library/Caches/ms-playwright'
 const shells=fs.existsSync(cache)?fs.readdirSync(cache).filter(n=>n.startsWith('chromium_headless_shell-')).sort().reverse():[]
 const exec=process.env.CHROME||shells.map(n=>cache+'/'+n+'/chrome-headless-shell-mac-arm64/chrome-headless-shell').find(f=>fs.existsSync(f))||chromium.executablePath()
 const b=await chromium.launch({executablePath:fs.existsSync(exec)?exec:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',args:['--enable-unsafe-swiftshader','--no-sandbox','--use-angle=swiftshader']})
 const errors=[]
 try{
 const p=await b.newPage({viewport:process.argv.includes('--tour')?{width:1100,height:710}:{width:1440,height:930},reducedMotion:'reduce'})
 p.setDefaultTimeout(70000)
 p.on('pageerror',e=>{console.log(e.stack?.slice(0,500));errors.push(e.message)})
 p.on('console',m=>{if(m.type()==='error'||m.type()==='warning')console.log(m.text().slice(0,160))})
 await p.goto('http://127.0.0.1:4177/?v=current')
 const wait=sel=>p.waitForSelector('#scene'+sel+'[data-busy="false"]',{state:'attached'})
 const snap=async n=>{await p.screenshot({path:'build/'+n+'.jpg',quality:92});console.log(n)}
 await wait('[data-ready=current]');await snap('start')
 const pins=p.locator('.pin:visible')
 assert.equal(await pins.count(),12)
 if(process.argv.includes('--tour')){
  await p.emulateMedia({reducedMotion:'no-preference'})
  await p.click('[data-id="green"]')
  await wait('[data-place=green]');await snap('amphitheater')
  await p.click('#next');await wait('[data-shot="1"]');await snap('tiers')
  await p.click('#walk');await wait('[data-mode=walk]')
  const pad=p.locator('[data-dir=w]'),box=await pad.boundingBox()
  await p.mouse.move(box.x+15,box.y+15);await p.mouse.down();await p.waitForTimeout(670);await p.mouse.up()
  await p.click('#compass');await p.click('#orbit');await wait('[data-mode=orbit]')
  await p.emulateMedia({reducedMotion:'reduce'})
  for(const [id,v] of Object.entries(require('../public/places.json'))){
   await p.fill('#search',v.title);await p.keyboard.press('Enter');await wait('[data-place='+id+'][data-shot="0"]')
   await snap('overview-'+id)
   await p.click('#walk');await wait('[data-mode=walk]');await snap('walk-'+id)
  }
  assert.deepEqual(errors,[])
  return
 }
 await p.click('#map');await wait('[data-mode=map]');await snap('map');assert.equal(await pins.count(),12)
 await p.click('#layers');await p.check('#inspect');await p.mouse.click(720,465)
 await p.waitForFunction(()=>document.getElementById('notification').textContent.startsWith('E '))
 await p.click('#layers');await p.uncheck('#inspect')
 await p.fill('#search','Rutgers Zone');await p.keyboard.press('Enter');await wait('[data-place=LSC][data-shot="1"]');await snap('zone')
 await p.click('#walk');await wait('[data-mode=walk]')
 await p.keyboard.down('w');await p.waitForTimeout(500);await p.keyboard.up('w');await snap('walk')
 await p.keyboard.press('Escape');await wait('[data-mode=orbit]')
 await p.fill('#search','beck');await p.keyboard.press('Enter');await wait('[data-place=BECK]')
 await p.selectOption('#shot','4');await wait('[data-shot="4"]');await snap('lower')
 await p.click('#solo');await snap('terrain')
 await p.click('#layers');await p.check('#bridge');await p.uncheck('#trees');await p.click('#layers')
 await p.fill('#search','bridge');await p.keyboard.press('Enter');await wait('[data-place=DIN]');await snap('bridge')
 await p.click('#dusk');await snap('dusk');await p.click('#dusk')
 await p.click('#home');await wait('[data-place=""]')
 await p.setViewportSize({width:390,height:844});await p.click('#home');await snap('phone');console.log(await pins.count())
 await p.click('#map');await wait('[data-mode=map]');await snap('phone-map');console.log(await pins.count())
 await p.fill('#search','Carr');await p.keyboard.press('Enter');await wait('[data-place=CARR]');await snap('phone-library')
 await p.click('#layers');await p.check('#contours');await snap('phone-settings')
 await p.selectOption('#compact','plaza');await wait('[data-ready=plaza]');await snap('earlier')
 assert.deepEqual(errors,[])
 }finally{await b.close()}
})().catch(e=>{console.error(e.stack.slice(0,400));process.exitCode=1})
