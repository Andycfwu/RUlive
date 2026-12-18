// Master smoke test. Pass the exact registered id. Always capture in a new folder.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
const {createHash}=require('node:crypto')
const {chromium}=require('../../master-round-5/node_modules/playwright-core')
const sharp=require('../../master-round-5/node_modules/sharp')
const pin=require('./baseline.json'),id=process.argv[2],root=path.resolve(__dirname,'../..')
const url='http://127.0.0.1:4177'
const baseline=path.join(root,'master-round-8'),shots=require('../../master-round-8/assets/after.json').shots
const reg=require('../../campus-map/releases.json').filter(v=>v.id===id)
assert.equal(reg.length,1,'Specify one registered release ID')
const hash=async stream=>{const h=createHash('sha256');for await(const chunk of stream)h.update(chunk);return h.digest('hex')}
const files=reg[0]
async function served(key,expected){
 const res=await fetch(url+key)
 assert.equal(res.status,200,key)
 const sha=await hash(res.body)
 assert.equal(sha,expected,key+' digest mismatch')
 return sha
}
async function main(){
 const glb=path.join(root,files.directory,'assets')
 const expected=require(path.join(glb,'assembly.json')).sha256
 assert.equal(await hash(fs.createReadStream(path.join(glb,'Livingston.glb'))),expected)
 if(id===pin.release)assert.equal(expected,pin.sha256)
 const info={id,sha256:await served('/model/'+id+'/campus.glb',expected),
  bridge:await served('/model/'+id+'/bridge.glb',pin.protected[pin.bridge_glb]),
  viewer:await served('/app.js',pin.protected['campus-map/build/app.js']),views:[]}
 const out=path.join(__dirname,'runs',id+'-'+Date.now())
 fs.mkdirSync(path.dirname(out),{recursive:true});fs.mkdirSync(out)
 const cache=process.env.HOME+'/Library/Caches/ms-playwright'
 const bins=fs.existsSync(cache)?fs.readdirSync(cache).sort().reverse().map(n=>cache+'/'+n+'/chrome-headless-shell-mac-arm64/chrome-headless-shell'):[]
 const exe=[process.env.CHROME,...bins,chromium.executablePath(),'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'].find(s=>s&&fs.existsSync(s))
 const b=await chromium.launch({executablePath:exe,args:['--enable-unsafe-swiftshader','--use-angle=swiftshader']})
 try{
  const errors=[],seen=new Set()
  const p=await b.newPage({viewport:{width:1280,height:888},reducedMotion:'reduce'})
  p.setDefaultTimeout(65000)
  p.on('pageerror',e=>errors.push(e.message))
  p.on('console',e=>{if(e.type()==='error')errors.push(e.text())})
  p.on('response',r=>{if(r.ok())seen.add(new URL(r.url()).pathname);else errors.push(r.url())})
  const stats=()=>p.locator('#scene').evaluate(el=>({...el.dataset}))
  const wait=(k,i)=>p.waitForSelector('#scene[data-ready="'+id+'"][data-place="'+k+'"][data-busy="false"][data-shot="'+i+'"]')
  const start=Date.now()
  await p.goto(url+'/?v='+id+'#DIN/7')
  await wait('DIN',7)
  info.loadMs=Date.now()-start
  for(const name of ['campus','bridge'])assert(seen.has('/model/'+id+'/'+name+'.glb'))
  await p.addStyleTag({content:'body > :not(#scene) { opacity:0 !important }'})
  for(const s of shots){
   await p.evaluate(h=>location.hash=h,s.id+'/'+s.index)
   await wait(s.id,s.index)
   assert.equal(await p.locator('#angle').textContent(),s.label)
   const t=await stats()
   assert(+t.triangles>0&&+t.calls>0)
   const capture=await p.screenshot({path:path.join(out,s.name+'.jpg'),quality:92})
   const raw=input=>sharp(input).resize(640,444).removeAlpha().raw().toBuffer()
   const x=await raw(capture),y=await raw(path.join(baseline,'previews',s.name+'-after.jpg'))
   let delta=0
   for(let i=0;i<x.length;i+=3)if(Math.max(...[0,1,2].map(j=>Math.abs(x[i+j]-y[i+j])))>12)delta++
   const change=+(delta*300/x.length).toFixed(3)
   info.views.push({view:s.name,angle:s.label,calls:+t.calls,triangles:+t.triangles,changed_percent:change})
  }
  await p.evaluate(()=>location.hash='DIN/7')
  await wait('DIN',7)
  await p.locator('#walk').evaluate(b=>b.click())
  await p.waitForSelector('#scene[data-mode=walk]')
  const move=async(key,fn)=>{
   await p.keyboard.down(key)
   try{await p.waitForFunction(fn,null,{timeout:20000})}finally{await p.keyboard.up(key)}
   return stats()
  }
  const through=await move('w',()=>{const t=document.querySelector('#scene').dataset;return t.blocked||+t.eye.split(',')[0]>-32.6})
  assert(!through.blocked)
  const side=await move('d',()=>!!document.querySelector('#scene').dataset.blocked)
  assert.equal(side.blocked,'site')
  info.walk={through:through.eye,side:side.eye,blocked:side.blocked}
  assert.deepEqual(errors,[])
  for(const field of ['calls','triangles'])info[field]=info.views.map(r=>r[field]).sort((a,b)=>a-b)[Math.floor(shots.length/2)]
  info.review=info.calls>pin.medians.calls*1.10||info.triangles>pin.medians.triangles*1.10
  fs.writeFileSync(path.join(out,'review.json'),JSON.stringify(info,null,2))
  console.log(out,info.calls,info.triangles,info.walk)
  if(info.review)console.warn('Performance review required')
 }finally{await b.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1})
