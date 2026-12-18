const path=require('path'),fs=require('fs'),crypto=require('crypto')
const dep=path.resolve('../../../master-round-5/node_modules')
const {chromium}=require(dep+'/playwright-core')
const host='../../../master-round-6/assets/Livingston.glb'
const sha=f=>crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex')
const log=JSON.parse(fs.readFileSync('../../../master-round-6/assets/assembly.json'))
if(sha(host)!==log.sha256||sha('../round-3/model.glb')!==log.files.RUL_TILLETT.sha256)throw Error('Host mismatch')
const cams=JSON.parse(fs.readFileSync('../../round-6/follow-up/cameras.json'))
const pos=([u,v,z])=>[197.249527+.81903635*u+.57374162*v,z-35,358.6853+.57374162*u-.81903635*v]
const local=(eye,target,fov,study)=>({eye:pos(eye),target:pos(target),fov,study})
const views={
 Signed:local([77.5,-20.1,38.02],[67.5,-24.45,38.9],49),
 Inside:local([72.42,-24.7,38.04],[67.15,-25.5,38.08],48),
 Circle:local([97.2,-33.9,38],[87.8,-33.8,39.67],51),
 Walk:local([43.8,-12.55,37.96],[50,-16.6,37.94],55),
 Side:local([24,-11,38],[40,-16.4,39.98],50),
 Return:local([-24,-9.3,38],[0,-10.45,45],48),
 Plaque:local([.4,-6.1,38],[5.9,-8.6,38.4],56),
 Lawn:local([-39,-22,37.6],[-10,-24,41.7],43),
 Reverse:local([77,-15,38.1],[68.1,-23.9,40.8],52),
 Towers:cams['4146-Towers'],Carr:cams['4146-Carr'],SE:cams['4146-SE'],
 F019:local([35,-65,37.13],[51,-61.6,38.55],53),F019Back:local([61,-65,38.1],[46,-61.5,38.85],53),
 Pier:local([-15,-20,37.02],[-11.3,-22,36.48],35),
 Study:local([77.5,-20.1,38.02],[67.5,-24.45,38.9],49,'Shallow')
}
for(let i=0;i<6;i++)views['Move'+i]=local([74.7,-21-i*.94,38.02],[67.35,-25.32,38.15],52)
fs.writeFileSync('cameras.json',JSON.stringify(views,null,2))
require(dep+'/esbuild').buildSync({entryPoints:['src/compare.js'],bundle:true,nodePaths:[dep],outfile:'.work/app.js'})
;(async()=>{
const b=await chromium.launch({executablePath:process.env.CHROME||process.env.HOME+'/Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell',args:['--enable-unsafe-swiftshader','--use-angle=swiftshader']})
try{
const files={host,prior:'../round-3/model.glb',new:'model.glb',Shallow:'studies/Recess.glb'}
const p=await b.newPage({offline:true});p.on('pageerror',console.error)
await p.route('http://local/**',rt=>{let f=rt.request().url().split('/').pop();return rt.fulfill(f?{path:files[f]}:{contentType:'text/html',body:'<body></body>'})})
await p.goto('http://local/');await p.addScriptTag({path:'.work/app.js'})
for(let rev of ['prior','new']){
 await p.evaluate(id=>window.load(id),rev)
 for(let [name,c] of Object.entries(views)){
  if(name==='Study'&&rev==='prior')continue;
  if(process.argv.length>2&&!process.argv.slice(2).includes(name))continue; const base64=await p.evaluate(cam=>window.preview(cam),c)
  fs.writeFileSync('previews/'+name+'-'+rev+'.jpg',Buffer.from(base64,'base64'))
  console.log(name,rev)
 }
}
}finally{await b.close()}
})().catch(e=>{console.error(e.message.slice(0,400));process.exitCode=1})
