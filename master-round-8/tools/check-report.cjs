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
 await p.goto('file://'+process.cwd()+'/previews/index.html')
 const e=k=>p.locator('#'+k)
 await p.waitForSelector('#tabs button')
 await p.screenshot({path:'build/review.jpg',quality:80})
 for(let i=0;i<11;i++){
  await e('view').selectOption(String(i))
  for(const k of ['old','new']){
   await e(k).click()
   await p.evaluate(()=>Promise.all([...document.images].map(im=>im.decode())))
   assert((await e('picture').getAttribute('src')).endsWith((k==='old'?'before':'after')+'.jpg'))
  }
 }
 for(const button of await e('tabs').locator('button').all()){
  await button.click()
  await e('aerial').evaluate(im=>im.decode())
  assert.equal(await e('area').inputValue(),await button.innerText())
 }
 await e('area').selectOption('')
 const count=await e('items').locator('tr').count()
 assert.equal(count,fs.readFileSync('assets/inventory.csv','utf8').trim().split('\n').length-1)
 await e('search').fill('LIV-BE-BIN')
 assert.equal(await e('items').locator('tr').count(),2)
 await e('search').fill('')
 await e('certainty').selectOption({label:'verified'})
 const verified=await e('items').locator('tr').count()
 assert.equal(verified,50)
 await p.setViewportSize({width:390,height:844})
 const overflow=await p.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
 assert.equal(overflow,0)
 assert.deepEqual(errors,[])
 console.log({count,verified,overflow})
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
