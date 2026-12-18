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
  for(const k of ['A','B','C'])book[k].views.push(...book[k].approach)
  await p.route('**/places.json*',r=>r.fulfill({json:book}))
 }
 const version=old?'business':'apartments'
 const url='http://127.0.0.1:4177/?v='+version
 await p.goto(url+'#C/5')
 const wait=(k,i)=>p.waitForSelector('#scene[data-ready='+version+'][data-place='+k+'][data-busy="false"][data-shot="'+i+'"]')
 const snap=async n=>{await p.screenshot({path:'previews/'+n+'.jpg',quality:94});console.log(n)}
 await wait('C',5)
 const style=await p.addStyleTag({content:'body > :not(#scene) { opacity:0 !important }'})
 for(const k of ['C','A','B']){
  const i=k==='C'?5:6
  if(k!=='C'){
   await p.fill('#search','Apartments '+k)
   await p.keyboard.press('Enter');await wait(k,0)
  }
  if(k!=='C')await p.selectOption('#shot',String(i))
  await wait(k,i)
  await snap(k+(old?'-before':'-after'))
  if(!old&&!process.argv.includes('--only')){
   for(let j=1;j<book[k].approach.length;j++){
    await p.selectOption('#shot',String(i+j));await wait(k,i+j)
    await snap(k+(j+i))
   }
  }
 }
 await style.evaluate(node=>node.remove())
 if(!old){
  await p.fill('#search','Apartments B Garden deck');await p.keyboard.press('Enter');await wait('B',13)
  await p.click('#walk');await p.waitForSelector('#scene[data-mode=walk]')
  const eye=()=>p.getAttribute('#scene','data-eye')
  const v=await eye()
  // Cross the high part of the deck. The channel is over a metre below it.
  await p.evaluate(()=>{
   window.steps=[]
   const canvas=document.querySelector('#scene')
   new MutationObserver(()=>window.steps.push(canvas.dataset.eye.split(',').map(Number))).observe(canvas,{attributes:true,attributeFilter:['data-eye']})
  })
  await p.keyboard.down('Shift');await p.keyboard.down('w')
  await p.waitForFunction(()=>window.steps.some(q=>q[2]<18.8))
  await p.keyboard.up('w');await p.keyboard.up('Shift')
  const steps=await p.evaluate(()=>window.steps)
  const high=steps.filter(q=>q[2]<38&&q[2]>31)
  assert(high.length>=3&&high.every(q=>q[1]>3.87),JSON.stringify(high))
  console.log('Across deck',steps.length,'frames',Math.min(...high.map(q=>q[1])))
  console.log('Deck walk',v,await eye());assert.notEqual(await eye(),v)
  await p.keyboard.press('Escape')
  await p.fill('#search','C Bike racks');await p.keyboard.press('Enter');await wait('C',6)
  await p.click('#layers');await p.uncheck('#trees');await p.click('#layers');await snap('bare')
  await p.click('#layers');await p.check('#trees');await p.click('#layers');await snap('viewer')
  await p.setViewportSize({width:400,height:840});await p.selectOption('#shot','9');await wait('C',9);await snap('phone')
 }
 assert.deepEqual(errors,[])
 }finally{await b.close()}
})().catch(e=>{console.error(e.stack.slice(0,500));process.exitCode=1})
