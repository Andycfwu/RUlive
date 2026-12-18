// Use the exact Round 5 audit viewer in memory. No preview grade or props.
const fs=require('node:fs'), path=require('node:path'), assert=require('node:assert/strict')
const {createHash}=require('node:crypto')
const root=path.resolve(__dirname,'../../../..')
const {chromium}=require(root+'/master-round-5/node_modules/playwright-core')
const read=p=>fs.readFileSync(path.join(root,p))
const files=require('../../../round-6/review/exports.json').inputs
const stage=process.argv[2]||'after'
const dst=path.join(__dirname,'../previews',stage)
fs.mkdirSync(dst,{recursive:true})
const models=files.map(f=>{
 if(stage==='after'&&f.label.endsWith('business-school/round-1/model.glb'))return fs.readFileSync(path.join(__dirname,'../model.glb')).toString('base64')
 const b=read(f.label)
 assert.equal(createHash('sha256').update(b).digest('hex'),f.sha256,f.label)
 return b.toString('base64')
})
const audit=read('master-round-5/build/audit.html').toString()
const insertion='t.scene.add(n.scene)'
assert(audit.includes(models[0]))
assert.equal(audit.split(insertion).length,2)
const additions=models.slice(1).map(b=>'t.scene.add((await new Nr().parseAsync(Uint8Array.from(atob("'+b+'"),v=>v.charCodeAt(0)).buffer,"")).scene.children[0]),').join('')
const html=audit.replace(insertion,additions+insertion)
const shots={}
function cameras(prefix,ox,oz,c,s,defs) {
 const conv=([u,v,h])=>[ox+c*u+s*v,h-35,oz+s*u-c*v]
 for (const [name,[eye,target,fov]] of Object.entries(defs))shots[prefix+'-'+name]={eye:conv(eye),target:conv(target),fov}
}
cameras('4181',-253.160992,248.638964,.80541967,.59270495,{
 Street:[[34,-73,37.7],[41,12,48],42],
 Threshold:[[24,38,38.48],[20.6,45,38.8],44],
 Beck:[[125,7,37.9],[81,10,48],45],
 BeckOblique:[[98,-8,38.2],[83,9,48],67],
 RoadSW:[[46.25,45,38.05],[46.25,11,44],57],
 Parking:[[-90,46,38.3],[1,47,49.4],44]
})
const master=require('../../../round-6/follow-up/cameras.json')
for(const k in shots)for(const prop of ['eye','target','fov'])assert([].concat(shots[k][prop]).every((a,i)=>Math.abs(a-[].concat(master[k][prop])[i])<1e-6))
cameras('4181',-253.160992,248.638964,.80541967,.59270495,{
 RoadNE:[[46.25,-22,37.1],[46.25,9,45],57],
 Reverse:[[53,49,38.6],[43,11,47],62],
 Lobby:[[16.4,16,38.4],[16.4,45,45.5],43],
 Left:[[14,38.5,38.45],[20.3,45,39.3],47],
 Right:[[26,38.5,38.45],[20.3,45,39.3],47],
 Court:[[97,72,38.7],[32,67,49],46],
 Seals:[[18.75,43.5,38],[18.1,45.35,38.25],51],
 Detail:[[76,-5,37.8],[71,0,40.5],48],
 Return:[[88,-4,38],[82,0,42],59],
 Roof:[[52,88,85],[21,72,63],56],
 Aerial:[[140,-76,142],[34,43,48],42],
 ...Object.fromEntries(Array.from({length:13},(_,i)=>['Sweep'+String(i).padStart(2,'0'),[[96,-2.4+i*.4,38.6],[83.52,5,44.7],65]]))
})
;(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM||process.env.HOME+'/Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell',args:['--enable-unsafe-swiftshader','--use-angle=swiftshader']})
 try {
  const page=await browser.newPage({viewport:{width:1024,height:640},offline:true,reducedMotion:'reduce'})
  const errors=[],results={}
  page.on('pageerror',e=>{errors.push(e.message);console.error(e.message.slice(0,300))})
  await page.route('http://localhost/',r=>r.fulfill({contentType:'text/html',body:html}))
  await page.goto('http://localhost/',{timeout:90000})
  await page.waitForSelector('canvas[data-camera="Campus"]',{timeout:60000})
  await page.addStyleTag({content:'main > :not(canvas){display:none!important}'})
  for(const [key,cam] of Object.entries(shots)){
   const shot=await page.evaluate(args=>window.probe(args),[key,cam])
   const err=Math.max(...[...cam.eye,...cam.target,cam.fov].map((v,i)=>Math.abs(v-[...shot.eye,...shot.target,shot.fov][i])))
   assert(err<1e-5,key+' camera error '+err)
   results[key]=shot
   await page.screenshot({path:path.join(dst,key.slice(5)+'.jpg'),quality:94})
   console.log(key,shot.mainPassTriangles)
  }
  assert.deepEqual(errors,[])
  fs.writeFileSync(path.join(dst,'cameras.json'),JSON.stringify(results,null,2)+'\n')
 } finally {await browser.close()}
})().catch(e=>{console.error(e.message.slice(0,400));process.exitCode=1})
