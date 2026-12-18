const path=require('path'),fs=require('fs'),crypto=require('crypto')
const dep=path.resolve('../../../master-round-5/node_modules')
const {chromium}=require(dep+'/playwright-core')
const host='../../../master-round-6-fit/assets/Livingston-fit.glb'
const sha=f=>crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex')
const log=JSON.parse(fs.readFileSync('../../../master-round-6-fit/assets/assembly.json'))
if(sha(host)!==log.sha256||sha('../round-2/model.glb')!==log.models.RUL_TILLETT.hash)throw Error('Host mismatch')
const cams=JSON.parse(fs.readFileSync('../../round-6/follow-up/cameras.json'))
const pos=([u,v,z])=>[197.249527+.81903635*u+.57374162*v,z-35,358.6853+.57374162*u-.81903635*v]
const local=(eye,target,fov,study)=>({eye:pos(eye),target:pos(target),fov,study})
const views={Return:local([-21,-10,38.5],[0,-11,44.8],47),Court:local([-11,2,38.03],[-3,-19,42.42],40),
 Steps:local([89,-10,38],[72,-29,40],43),Reverse:local([73,-9,38.08],[71,-26,40.76],48),
 Portico:local([-5,-5,38.04],[0,-19,40.4],54),Pier:local([-15,-20,37.02],[-11.3,-22,36.48],35),Foot:local([-2,3.7,37.64],[1.6,-1.19,37.77],49),
 Towers:cams['4146-Towers'],Carr:cams['4146-Carr'],SE:cams['4146-SE'],Parking:cams['4146-Parking'],
 F019:local([35,-65,37.13],[51,-61.6,38.55],53),F019Back:local([61,-65,38.1],[46,-61.5,38.85],53),
 Pocket:local([89,-10,38],[72,-29,40],43,'Pocket'),
 Canopy:local([35,-65,37.13],[51,-61.6,38.55],53,'Canopy'),CanopyBack:local([61,-65,38.1],[46,-61.5,38.85],53,'Canopy'),
 Loading:local([35,-65,37.13],[51,-61.6,38.55],53,'Loading')}
for(let i=0;i<8;i++)views['Move'+i]=local([-8+i*.78,-1-i*.61,38.2],[0,-14,44.01],51)
fs.writeFileSync('cameras.json',JSON.stringify(views,null,2))
require(dep+'/esbuild').buildSync({entryPoints:['src/compare.js'],bundle:true,nodePaths:[dep],outfile:'.work/app.js'})
;(async()=>{
const b=await chromium.launch({executablePath:process.env.CHROME||process.env.HOME+'/Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell',args:['--enable-unsafe-swiftshader','--use-angle=swiftshader']})
try{
const files={host,prior:'../round-2/model.glb',new:'model.glb',Pocket:'../round-2/studies/Pocket.glb',Loading:'../round-2/studies/Loading.glb', Canopy:'../round-2/studies/Canopy.glb'}
const p=await b.newPage({offline:true});p.on('pageerror',console.error)
await p.route('http://local/**',rt=>{let f=rt.request().url().split('/').pop();return rt.fulfill(f?{path:files[f]}:{contentType:'text/html',body:'<body></body>'})})
await p.goto('http://local/');await p.addScriptTag({path:'.work/app.js'})
for(let rev of ['prior','new']){
 await p.evaluate(id=>window.load(id),rev)
 for(let [name,c] of Object.entries(views)){
  if(process.argv.includes("extra")&&!["Reverse","Pier"].includes(name)) continue; const base64=await p.evaluate(cam=>window.preview(cam),c)
  fs.writeFileSync('views/'+name+'-'+rev+'.jpg',Buffer.from(base64,'base64'))
  console.log(name,rev)
 }
}
}finally{await b.close()}
})().catch(e=>{console.error(e.message.slice(0,400));process.exitCode=1})
