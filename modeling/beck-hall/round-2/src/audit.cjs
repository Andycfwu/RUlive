// Private adaptation of the coordinator's capture.cjs. Only in-memory additions.
const fs=require('node:fs'), path=require('node:path'), assert=require('node:assert/strict')
const {createHash}=require('node:crypto')
const root=path.resolve(__dirname,'../../../..')
const {chromium}=require(root+'/master-round-5/node_modules/playwright-core')
const read=p=>fs.readFileSync(path.join(root,p))
const files=require(root+'/modeling/round-6/review/exports.json').inputs
const models=files.map(f=>{
 const b=read(f.label)
 assert.equal(createHash('sha256').update(b).digest('hex'),f.sha256,f.label)
 return b.toString('base64')
})
const audit=read('master-round-5/build/audit.html').toString()
const insertion='t.scene.add(n.scene)'
assert(audit.includes(models[0]))
assert.equal(audit.split(insertion).length,2)
const refs=require(root+'/modeling/round-6/follow-up/cameras.json')
const shots=Object.fromEntries(Object.entries(refs).filter(([k])=>k.startsWith('4145-')).map(([k,{eye,target,fov}])=>[k.slice(5),{eye,target,fov}]))
const pose=(x,d,h)=>[ -111.74281-.807864*x+.58937*d,h-35,272.94198-.58937*x-.807864*d ]
for(const [k,x,dx] of [['Left',1.63,3.28],['Right',8.5,-3.28]])shots[k]={eye:pose(x,1.86,38.64),target:pose(x+dx,-.11,38.25),fov:47}
for(let j=0;j<=40;j++){
 const x=1.73+j*.17
 shots['Move'+String(j).padStart(2,'0')]={eye:pose(x,1.13,38.105),target:pose(x+.76,-1.37,37.775),fov:42}
}
const saved={}
async function pass(browser,prefix,asset){
 const scene=models.slice(1)
 if(asset)scene[0]=fs.readFileSync(asset).toString('base64')
 const additions=scene.map(b=>'t.scene.add((await new Nr().parseAsync(Uint8Array.from(atob("'+b+'"),v=>v.charCodeAt(0)).buffer,"")).scene.children[0]),').join('')
 const html=audit.replace(insertion,additions+insertion)
 const page=await browser.newPage({viewport:{width:1024,height:640},offline:true,reducedMotion:'reduce'})
 const errors=[]
 page.on('pageerror',e=>errors.push(e.message))
 await page.route('http://localhost/',r=>r.fulfill({contentType:'text/html',body:html}))
 await page.goto('http://localhost/',{timeout:90000})
 await page.waitForSelector('canvas[data-camera="Campus"]',{timeout:90000})
 await page.addStyleTag({content:'main > :not(canvas){display:none!important}'})
 for(const [key,cam] of Object.entries(shots)){
   if(prefix==='Trial-' && key!=='FullNotch') continue
   const shot=await page.evaluate(args=>window.probe(args),[key,cam])
   const err=Math.max(...[...cam.eye,...cam.target,cam.fov].map((v,i)=>Math.abs(v-[...shot.eye,...shot.target,shot.fov][i])))
   assert(err<1e-5,key+' camera error '+err)
   saved[prefix+key]=shot
   const move=key.startsWith('Move')
   await page.screenshot({path:(move?'.work/':'previews/')+prefix+key+'.png'})
   if(!move||key==='Move40')console.log(prefix+key,shot.mainPassTriangles,err)
 }
 assert.deepEqual(errors,[])
 await page.close()
}
;(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM||process.env.HOME+'/Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell',args:['--enable-unsafe-swiftshader','--use-angle=swiftshader']})
 try {
  console.log(browser.version())
  await pass(browser,'Before-')
  await pass(browser,'','model.glb')
  await pass(browser,'Trial-','previews/NotchStudy.glb')
  fs.writeFileSync('previews/audit.json',JSON.stringify(saved,null,2)+'\n')
 }finally{await browser.close()}
})().catch(e=>{console.error(e.stack.slice(0,700));process.exitCode=1})
