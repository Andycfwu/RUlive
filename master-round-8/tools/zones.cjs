const {chromium}=require('../../master-round-5/node_modules/playwright-core'),assert=require('node:assert/strict'),fs=require('node:fs')
process.chdir(__dirname+'/..')
;(async()=>{
 const cache=process.env.HOME+'/Library/Caches/ms-playwright'
 const shells=fs.existsSync(cache)?fs.readdirSync(cache).filter(n=>n.startsWith('chromium_headless_shell-')).sort().reverse():[]
 const exec=process.env.CHROME||shells.map(n=>cache+'/'+n+'/chrome-headless-shell-mac-arm64/chrome-headless-shell').find(f=>fs.existsSync(f))||chromium.executablePath()
 const b=await chromium.launch({executablePath:fs.existsSync(exec)?exec:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',args:['--enable-unsafe-swiftshader','--no-sandbox','--use-angle=swiftshader']})
 const errors=[]
 try{
 const p=await b.newPage({viewport:{width:960,height:696},reducedMotion:'reduce'})
 p.setDefaultTimeout(70000)
 p.on('pageerror',e=>{console.log(e.stack?.slice(0,500));errors.push(e.message)})
 p.on('console',m=>{if(m.type()==='error')errors.push(m.text().slice(0,260));if(m.type()==='error'||m.type()==='warning')console.log(m.text().slice(0,160))})
 const pl=JSON.parse(fs.readFileSync('../campus-map/public/places.json'))
 const base=pl.green.views.length
 const centres=[[172,848],[346,924],[303,832],[421,788],[535,654],[42,609],[132,571],[223,654],[324,645],[244,589],[64,409],[287,517],[415,464],[494,461],[385,364]]
 for(const [i,[x,y]] of centres.entries()){
  const height=[132,127,125,130,145,180,115,91,113,105,163,135,113,122,124][i]
  pl.green.views.push(['Z'+(i+1),[x-250,height,904-y],[x-235,1,849-y],60])
 }
 // Walk both patio flights from the lower landing. The exterior overview faces a wall.
 pl.green.views.push(['Patio north',[47.3875,1.49,186.5603],[49.3291,1.94,187.971],60],['Patio south',[44.525,1.49,190.5002],[46.4666,1.94,191.9109],60])
 await p.route('**/places.json',route=>route.fulfill({json:pl}))
 await p.goto('http://127.0.0.1:4177/?v=environment#green/'+base)
 const go=async(k,n)=>{
  await p.evaluate(hash=>location.hash=hash,k+'/'+n)
  await p.waitForSelector('#scene[data-ready=environment][data-place='+k+'][data-mode=orbit][data-busy="false"][data-shot="'+n+'"]')
 }
 const stats=()=>p.locator('#scene').evaluate(el=>({...el.dataset}))
 await go('green',base)
 await p.addStyleTag({content:'body > :not(#scene) { opacity:0 !important }'})
 const report={version:'environment',aerial:[],walk:[]}
 for(let i=0;i<centres.length;i++){
  await go('green',base+i)
  const zone=String(i+1).padStart(2,'0')
  await p.screenshot({path:'previews/z'+zone+'.jpg',quality:88})
  const {calls,triangles}=await stats()
  report.aerial.push({zone,calls,triangles,view:pl.green.views[base+i]})
  console.log('overview',zone,calls,triangles)
 }
 for(const [k,i] of [['BECK',6],['BECK',7],['CARR',4],['LSH',6],['C',13],['DIN',6],['A',15],['LSC',6],['green',base+15],['green',base+16]]){
  await go(k,i)
  await p.locator('#walk').evaluate(b=>b.click())
  await p.waitForSelector('#scene[data-mode=walk]')
  const start=await stats()
  const min=k==='green'?2.08:1.4
  await p.keyboard.down('w')
  try {await p.waitForFunction(([v,min])=>{
    const e=document.querySelector('#scene').dataset
    return e.blocked||Math.hypot(...e.eye.split(',').map((x,i)=>Number(x)-v[i]))>min
   },[start.eye.split(',').map(Number),min],{timeout:15000})}finally{await p.keyboard.up('w')}
  const end=await stats()
  report.walk.push({id:k,index:i,start:start.eye,end:end.eye,stop:end.blocked})
  console.log(k,i,start.eye,end.eye,end.blocked)
  await p.keyboard.press('Escape')
 }
 assert.deepEqual(errors,[])
 fs.writeFileSync('assets/zone-views.json',JSON.stringify(report,null,2))
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
