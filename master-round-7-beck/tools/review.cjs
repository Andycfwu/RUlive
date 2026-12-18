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
 p.on('console',m=>{if(m.type()==='error'||m.type()==='warning')console.log(m.text().slice(0,160))})
 await p.goto('http://127.0.0.1:4177/#BECK/6')
 const wait=sel=>p.waitForSelector('#scene[data-ready=beck][data-place=BECK][data-busy="false"]'+sel,{state:'attached'})
 const snap=async n=>{await p.screenshot({path:'previews/'+n+'.jpg',quality:95});console.log(n)}
 await wait('[data-shot="6"]')
 const shots={4:'door',6:'stairs',7:'ramp',8:'return',9:'upper',10:'top',11:'overview',12:'guard',13:'turn',14:'bottom'}
 for(const i of [6,7,4,11,9,10,8,12,13,14]){
  if(i!==6)await p.selectOption('#shot',String(i))
  await wait('[data-shot="'+i+'"]')
  assert.equal(await p.locator('#solo').getAttribute('aria-pressed'),'false')
  await snap(shots[i])
 }
 await p.fill('#search','stairs');await p.keyboard.press('Enter');await wait('[data-shot="6"]')
 await p.click('#walk');await wait('[data-mode=walk]')
 await p.keyboard.down('w');await p.waitForTimeout(700);await p.keyboard.up('w')
 await p.keyboard.press('Escape');await wait('[data-mode=orbit]')
 await p.setViewportSize({width:400,height:840})
 await p.selectOption('#shot','6');await wait('[data-shot="6"]');await snap('mobile')
 assert.deepEqual(errors,[])
 }finally{await b.close()}
})().catch(e=>{console.error(e.stack.slice(0,500));process.exitCode=1})
