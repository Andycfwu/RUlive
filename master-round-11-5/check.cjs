const {chromium}=require('../master-round-5/node_modules/playwright-core'),fs=require('fs'),assert=require('assert')
const browser=()=>chromium.launch({executablePath:process.env.HOME+'/Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell',args:['--use-gl=angle','--use-angle=metal','--enable-unsafe-webgpu']})
const origin='http://127.0.0.1:4315/',manifest=require('./out/manifest.json'),sha=require('crypto').createHash('sha256').update(fs.readFileSync('out/manifest.json')).digest('hex')
const ids=['3133','6290','8320','4160','3834']
async function settle(p){
 await p.waitForFunction(()=>window.RUN&&!RUN.snapshot().busy&&RUN.snapshot().readyAt!=null)
 await p.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r()))))
 const s=await p.evaluate(()=>RUN.snapshot())
 assert.equal(s.hash,sha);assert(!s.errors.length);assert(s.identity)
 assert.equal(s.roots.length,new Set(s.roots).size)
 return s
}
async function open(b,w=1280){
 const p=await b.newPage({viewport:{width:w,height:w<720?844:800},hasTouch:w<720})
 p.on('pageerror',e=>{console.error('PAGE ERROR',e.message)})
 p.on('console',e=>{if(e.type()==='error')console.error('ERROR',e.text().slice(0,1000))})
 return p
}
async function check(b){
 const results=[]
 for(const width of process.env.MOBILE?[390]:[1280])for(const id of (process.argv.length>2?process.argv.slice(2):ids)){
  const p=await open(b,width),name=width+'-'+id
  await p.goto(origin+'?building='+id+'&view=eye&shot='+(id==='3834'?17:2)+'&study=1')
  const s=await settle(p),wire=await p.evaluate(()=>[...performance.getEntriesByType('resource'),...performance.getEntriesByType('navigation')].reduce((n,r)=>n+r.transferSize,0))
  console.log(name,s.mode,s.shot,s.live.filter(([x])=>x.includes(id)),s.cuts,s.siteBodies,wire,s.calls,s.triangles,s.bufferBytes+s.textureEstimate,s.position,s.blocked)
  results.push({name,s,wire})
  await p.screenshot({path:'proof/'+name+'.jpg',quality:87})
  const list=[...s.liveHashes.filter(([k])=>k==='building:'+id||k.includes('r11:'))]
  await p.locator('#compare').click({timeout:3000})
  const old=await settle(p)
  console.log('before',old.baseline,old.live.filter(([x])=>x.includes(id)),old.position)
  await p.screenshot({path:'proof/'+name+'-before.jpg',quality:83})
  await p.keyboard.press('b')
  const back=await settle(p)
  assert.deepEqual(s.position,old.position);assert.deepEqual(s.position,back.position)
  assert(old.baseline&&!back.baseline)
  for(const [k,h] of list)assert.equal(back.liveHashes.find(a=>a[0]===k)?.[1],h)
  await p.close()
  fs.writeFileSync('proof/test-'+width+'.json',JSON.stringify(results))
 }
}
module.exports={browser,open,settle,origin,manifest,sha,ids}
if(require.main===module)(async()=>{const b=await browser();try{await check(b)}finally{await b.close()}})()
