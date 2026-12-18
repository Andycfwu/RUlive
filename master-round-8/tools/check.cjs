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
 const before=process.argv.includes('--before')
 const version=before?'apartments':'environment',suffix=before?'before':'after'
 const url='http://127.0.0.1:4177/?v='+version
 const views=JSON.parse(fs.readFileSync('assets/scene.json')).views
 const shots=[['club','DIN',7,0],['court','DIN',8,1],['banner','DIN',9,2],['c','C',13,0],['beck','BECK',15,0],['henry','A',13,0],['east','LSH',21,0],['air','DIN',10,3],['qdoba','A',14,1],['rack','A',15,2],['patio','LSC',6,0]]
 const results={version,shots:[]}
 if(before){
  const places=JSON.parse(fs.readFileSync('../campus-map/public/places.json'))
  // Reuse DIN's fixed indices on the comparison build to avoid changing the viewer.
  places.DIN.views.push(...shots.map(([name,id,index,item])=>views[id][item]))
  await p.route('**/places.json',route=>route.fulfill({json:places}))
 }
 const time=Date.now()
 await p.goto(url+'#DIN/7')
 const wait=(k,i)=>p.waitForSelector('#scene[data-ready='+version+'][data-place='+k+'][data-busy="false"][data-shot="'+i+'"]')
 const stats=()=>p.locator('#scene').evaluate(el=>({...el.dataset}))
 await wait('DIN',7)
 results.loadMs=Date.now()-time
 await p.addStyleTag({content:'body > :not(#scene) { opacity:0 !important }'})
 for(const [i,[name,id,index,j]] of shots.entries()){
  const [k,n]=before?['DIN',7+i]:[id,index]
  await p.evaluate(hash=>location.hash=hash,k+'/'+n)
  await wait(k,n)
  const v=await stats()
  const image='previews/'+name+'-'+suffix+'.jpg'
  await p.screenshot({path:image,quality:92})
  const shot={name,id,index,label:views[id][j][0],calls:+v.calls,triangles:+v.triangles}
  console.log(shot.name,shot.calls,shot.triangles)
  results.shots.push(shot)
  fs.writeFileSync('assets/'+suffix+'.json',JSON.stringify(results,null,2))
 }
 if(!before){
  await p.evaluate(()=>location.hash='#DIN/7')
  await wait('DIN',7)
  await p.locator('#walk').evaluate(b=>b.click())
  await p.waitForSelector('#scene[data-mode=walk]')
  const start=await stats()
  async function move(key,until){
   await p.keyboard.down(key)
   try{await p.waitForFunction(until,null,{timeout:18000})}
   finally{await p.keyboard.up(key)}
   return stats()
  }
  const first=await move('w',()=>{const e=document.querySelector('#scene').dataset;return e.blocked||Number(e.eye.split(',')[0])> -32.6})
  const stop=await move('d',()=>!!document.querySelector('#scene').dataset.blocked)
  console.log({start,first,stop})
  assert(!first.blocked);assert.equal(stop.blocked,"site")
  results.walk={start,first,stop}
 }
 assert.deepEqual(errors,[])
 fs.writeFileSync('assets/'+suffix+'.json',JSON.stringify(results,null,2))
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
