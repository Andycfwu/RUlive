const fs=require('fs'),assert=require('node:assert/strict')
const {chromium}=require('../../../../master-round-5/node_modules/playwright-core')
const master='../../../master-round-6-fit/'
const path=require('path'),mod=path.resolve('../../../master-round-5/node_modules')
const raw=fs.readFileSync(master+'tools/view.js','utf8')
const select=(a,b)=>raw.substring(raw.indexOf(a),raw.indexOf(b,raw.indexOf(a)))
const src=select('import *','const views=')+select('scene.background','function draw()')+fs.readFileSync('src/frame.js','utf8').replace('// FIT_LIGHT',select('batchFacades(model)\n',' for(const [i,key]').replace('[model,oldGround]','[model]'))
const js=require(mod+'/esbuild').buildSync({stdin:{contents:src,resolveDir:path.resolve(master+'tools')},write:false,bundle:true,nodePaths:[mod],target:'es2021'}).outputFiles[0].text
const views={}
const fixed=require('../../round-5/cameras.json')
for(const id of ['03-balcony','02-corner','01-crossing'])views[id]=fixed[id]
views.patio={eye:[34,2.3,179.5],target:[48.6,4,190],fov:46}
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
 'oblique':[[-7.2,39,37.35],[-3.45,33.6,35.45],54],
 'oblique2':[[-6.6,26,37.25],[-3.35,33.4,35.47],52],
 'beam':[[31,109,38],[34,100,39],52],
 'reverse':[[5,73,41],[9,44,39.27],49],
 'roof':[[-36,32,79],[20,41,41],61],
 'street':[[51,118,38.2],[40,98,39.7],47],
 'plaza':[[72,9,36.9],[62,25,38.5],55]
})){views[key]={eye:xyz(a),target:xyz(b),fov}}
const mode=process.argv[2]
const files=['../../../master-round-6/assets/Livingston.glb',...({before:[],after:['model.glb'],site:['model.glb','site-study/patio.glb']}[mode])]
assert.equal(require('crypto').createHash('sha256').update(fs.readFileSync(files[0])).digest('hex'),'95fcadf882cd198bf98718c92e4d79c800131e8dad7d67a9c332fd499fa06eac')
fs.writeFileSync('cameras.json',JSON.stringify(views,null,2))
const lamps=[]
const html='<style>body{margin:0;overflow:hidden}</style><canvas id="canvas"></canvas><script>const LAMPS='+JSON.stringify(lamps)+',FILES='+JSON.stringify(files.map((_,i)=>'/'+i+'.glb'))+';'+js+'</script>'
;(async()=>{
 const b=await chromium.launch({...(process.env.CHROME?{executablePath:process.env.CHROME}:{channel:'chrome'}),args:['--enable-unsafe-swiftshader','--use-angle=swiftshader']})
 try{
 const page=await b.newPage({viewport:{width:1024,height:640},offline:true,reducedMotion:'reduce'})
 const errs=[];page.on('pageerror',e=>{console.error(e.message);errs.push(e.message)})
 await page.route('http://localhost/**',r=>{
  let path=new URL(r.request().url()).pathname.slice(1)
  return path===''?r.fulfill({contentType:'text/html',body:html}):r.fulfill({contentType:'model/gltf-binary',path:files[parseInt(path)]})
 })
 await page.goto('http://localhost/',{timeout:90000})
 await page.waitForSelector('canvas[data-camera="Campus"]',{timeout:60000})
 await page.addStyleTag({content:'main > :not(canvas){display:none!important}'})
 for(const [id,view] of Object.entries(views)){
  if(process.argv[3]&&!process.argv[3].split(',').includes(id))continue
  const actual=await page.evaluate(args=>window.probe(args),[id,view])
  const err=Math.max(...[...view.eye,...view.target,view.fov].map((v,i)=>Math.abs(v-[...actual.eye,...actual.target,actual.fov][i])))
  assert(err<1e-5)
  const name=(mode==='motion'?'previews/move/':'previews/'+mode+'-')+id+'.png'
  const bytes=await page.screenshot({path:name})
  console.log(id,err,actual.mainPassTriangles)
 }
 assert.deepEqual(errs,[])
 }finally{await b.close()}
})()
