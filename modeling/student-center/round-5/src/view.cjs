// In-memory only. Preserve master's embedded model, audit shell and camera function on disk.
const fs=require('fs'),assert=require('node:assert/strict')
const {chromium}=require('../../../../master-round-4-lsc/node_modules/playwright-core')
const master='../../../master-round-4-lsc/',packet='../../round-5/4160/baseline/'
const original=fs.readFileSync(master+'build/audit.html','utf8')
const views=JSON.parse(fs.readFileSync(packet+'cameras.json'))
const ids=Object.keys(views)
function xyz([u,v,h]){
 const a=Math.PI/5,c=Math.cos(a),s=Math.sin(a)
 return [29.32706944+c*u+s*v,h-35,217.62807059+s*u-c*v]
}
for(const [key,[a,b,fov]] of Object.entries({
 'balcony-detail':[[-10,34,36.98],[-.5,32.94,38.66],55],
 'guard':[[-8,25.7,40.7],[-1.3,33.3,40.55],47],
 'patio-left':[[-5.2,36.1,36.59],[-.42,35.5,36.65],53],
 'patio-right':[[-5.3,30.1,36.54],[-.4,31,36.6],51],
 'wrap':[[-7.8,-6.4,36.83],[2.5,2.8,39.62],56],
 'shades':[[-8.7,16.44,36.96],[.33,9.85,39.46],53],
 'crossing-detail':[[18.4,-7.4,36.95],[18.5,4,37.4],45],
 'brick-detail':[[13,63.3,37.75],[22.5,65.45,37.93],43],
 'service-detail':[[84,70,37.34],[67,77,38.63],48],
 'reverse':[[5,73,41],[9,44,39.27],49],
 'roof':[[-36,32,79],[20,41,41],61],
 'street':[[51,118,38.2],[40,98,39.7],47],
 'plaza':[[72,9,36.9],[62,25,38.5],55]
})){views[key]={eye:xyz(a),target:xyz(b),fov}}
fs.writeFileSync('cameras.json',JSON.stringify(views,null,2)+'\n')
const mode=process.argv[2],before=mode==='before',study=mode==='study'
const p=study?'studies/openings.glb':'model.glb'
let html=original
if(!before){
 const change='t.scene.add(n.scene)'
 const inject=`{const old=t.scene.getObjectByName('RUL_LSC'),fresh=(await new Nr().parseAsync(Uint8Array.from(atob("${fs.readFileSync(p).toString('base64')}"),v=>v.charCodeAt(0)).buffer,"")).scene.children[0];if(old.parent!==t.scene||fresh.name!==old.name)throw Error("unexpected root");fresh.userData=old.userData;const index=t.scene.children.indexOf(old);t.scene.remove(old);t.scene.add(fresh);t.scene.children.splice(index,0,t.scene.children.pop());if(t.scene.children.filter(v=>v.name==='RUL_LSC').length!==1)throw Error("double root");} `
 assert.equal(original.split(change).length,2)
 html=original.replace(change,inject+change)
}
;(async()=>{
 const b=await chromium.launch({...(process.env.CHROME?{executablePath:process.env.CHROME}:{channel:'chrome'}),args:['--enable-unsafe-swiftshader','--use-angle=swiftshader']})
 try{
 const page=await b.newPage({viewport:{width:960,height:600},offline:true,reducedMotion:'reduce'})
 const errs=[];page.on('pageerror',e=>{console.error(e.message);errs.push(e.message)})
 await page.route('http://localhost/',r=>r.fulfill({contentType:'text/html',body:html}))
 await page.goto('http://localhost/')
 await page.waitForSelector('canvas[data-camera="Campus"]',{timeout:60000})
 await page.addStyleTag({content:'main > :not(canvas){display:none!important}'})
 for(const [id,view] of Object.entries(views)){
  if(process.argv[3]&&!process.argv[3].split(',').includes(id))continue
  const actual=await page.evaluate(args=>window.probe(args),[id,view])
  const err=Math.max(...[...view.eye,...view.target,view.fov].map((v,i)=>Math.abs(v-[...actual.eye,...actual.target,actual.fov][i])))
  assert(err<1e-5)
  const name='previews/'+(before?'before-':study?'study-':'')+id+'.png'
  const bytes=await page.screenshot({path:name})
  console.log(id,err,actual.mainPassTriangles,before&&ids.includes(id)?'matches packet '+bytes.equals(fs.readFileSync(packet+id+'.png')):'')
 }
 assert.deepEqual(errs,[])
 }finally{await b.close()}
})()
