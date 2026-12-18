const fs=require('fs'),assert=require('node:assert/strict')
const {chromium}=require('../../../../master-round-5/node_modules/playwright-core')
const master='../../../master-round-6-fit/'
const path=require('path'),mod=path.resolve('../../../master-round-5/node_modules')
const raw=fs.readFileSync(master+'tools/view.js','utf8')
const select=(a,b)=>raw.substring(raw.indexOf(a),raw.indexOf(b,raw.indexOf(a)))
const src=select('import *','const views=')+select('scene.background','function draw()')+fs.readFileSync('src/frame.js','utf8').replace('// FIT_LIGHT',select('batchFacades(model)\n',' for(const [i,key]').replace('[model,oldGround]','[model]'))
const js=require(mod+'/esbuild').buildSync({stdin:{contents:src,resolveDir:path.resolve(master+'tools')},write:false,bundle:true,nodePaths:[mod],target:'es2021'}).outputFiles[0].text
const cams={
 'sign-day':[[10.76,-17.3,36.91],[10.76,-33,38.725],38],
 'angle-day':[[17.35,-19,36.91],[10.8,-30.85,38.395],43],
 'sign-evening':[[10.76,-17.3,36.91],[10.76,-33,38.725],38],
 'angle-evening':[[17.35,-19,36.91],[10.8,-30.85,38.395],43],
 'arcade':[[36,-49,36.88],[29,-41,38.75],61],
 'rail':[[5.85,-14.4,36.96],[-5,-23,38.3],54],
 'student-end':[[8,-12,36.97],[0,-2.9,38.93],60],

 'bank-detail':[[11.8,-29.4,36.91],[10.42,-34.34,36.93],42],
 'club-detail':[[-29.0,-68.87,36.9],[-23.6,-67.0,36.97],40],
 'stair-flight':[[32.4,-28.65,36.89],[23,-31.18,39.06],51],
 'lsc-return':[[-1,-4,36.96],[.3,.2,39.94],61],
 'hall-return':[[1.8,-18,36.95],[-.28,-24.46,40.24],54],
 'ledge':[[14,-62,52],[0,-51,47.72],37],
 'roof-low':[[32,-91,59],[11,-73,41],56],
 'roof-high':[[-8,-108,62],[6,-73,43],52],

 court:[[28,-15.4,37.15],[14,-32,40.39],54],
 dining:[[8.3,-19.2,36.88],[11,-34,37.6],44],
 stair:[[38,-19,36.94],[22,-32,41.3],51],
 carr:[[49,-48,36.9],[27,-47,38.86],46],
 club:[[-46,-64,36.94],[-23.9,-67.4,41.62],48],
 'club-near':[[-36,-66.5,36.87],[-24,-67.2,38.3],46],
 beck:[[-43,-92,37],[-19,-65,41],49],
 south:[[37,-133,37], [6,-102,38.75],51],
 service:[[54,-82,36],[24,-77,37.98],57],
 north:[[-31,-8,36.93],[-12,-29,40.6],54],
 roof:[[57,-70,134],[0,-60,41],64],
 'bridge-nw':[[-26,-12.5,36.9],[0,-12.5,38.7],43],
 'bridge-se':[[24,-14.5,36.93],[0,-13.5,38.9],45],
 'under-nw':[[-6,-13,36.85],[5,-13,37.38],63],
 'under-se':[[6,-13,36.85],[-4,-13,37.28],63],
 'joint-lsc':[[-9,-13,36.96],[0,-2,38.44],53],
 'joint-din':[[11,-11,36.97],[.3,-24.2,39.42],53],
 'west-pair':[[-3.75,-8.4,36.86],[-3.7,1.2,37.24],42],
 'east-pair':[[4.1,-8.4,36.86],[4,1.25,37.24],42],
 'doors':[[.4,-8.9,36.85],[.5,2,37.5],55]
}
function xyz([u,v,h]){
 const a=Math.PI/5,c=Math.cos(a),s=Math.sin(a)
 return [45.817055+c*u+s*v,h-35,225.683638+s*u-c*v]
}
let views={}
for(const [id,[eye,target,fov]] of Object.entries(cams))views[id]={eye:xyz(eye),target:xyz(target),fov}
const mode=process.argv[2], historic=mode==='before'
const match=require('../../../round-6/follow-up/cameras.json')
for(const [key,cam] of Object.entries(match))if(key.startsWith('4176-')){
 const mine=views[key.slice(5)]
 for(const k of ['eye','target','fov'])assert([].concat(cam[k]).every((x,i)=>Math.abs(x-[].concat(mine[k])[i])<1e-9))
}
const files=[master+'assets/Livingston-fit.glb',...({before:['../round-2/model.glb','../round-2/bridge/model.glb'],hall:['model.glb'],after:['model.glb','bridge/model.glb'],study:['studies/carr-service.glb'],motion:['model.glb','bridge/model.glb']}[mode])]
const manifest=JSON.parse(fs.readFileSync(master+'assets/assembly.json'))
assert.equal(require('crypto').createHash('sha256').update(fs.readFileSync(files[0])).digest('hex'),manifest.sha256)
if(mode==='motion'){
 views={}
 for(const [key,delta] of [['sign-day',[2.75,0]],['rail',[2.0,0]],['bank-detail',[1.55,0]],['club-detail',[0,1.7]],['stair-flight',[0,2.25]],['lsc-return',[1.8,0]],['hall-return',[2.1,0]],['bridge-nw',[0,3.5]]]){
  const [eye,target,fov]=cams[key]
  for(let i=0;i<9;i++)views[key+'-'+i]={eye:xyz(eye.map((x,j)=>x+(delta[j]||0)*(i-4)/4)),target:xyz(target),fov}
 }
}
fs.writeFileSync(mode==='motion'?'motion.json':'cameras.json',JSON.stringify(views,null,2)+'\n')
const lamps=[[7.69,-33.44,38.12],[13.63,-33.44,38.12]].map(xyz)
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
