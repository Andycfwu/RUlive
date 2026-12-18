const path=require('path'),fs=require('fs'),crypto=require('crypto')
const dep=path.resolve('../../../master-round-5/node_modules')
const {chromium}=require(dep+'/playwright-core')
const host='../../../master-round-6/assets/Livingston.glb'
const sha=f=>crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex')
const log=JSON.parse(fs.readFileSync('../../../master-round-6/assets/assembly.json'))
if(sha(host)!==log.sha256||sha('../round-3/model.glb')!=='45cf6ba62df392b79b7770e373013b13a842c10e680b6b7b08a09359092f9135')throw Error('Host mismatch')
const c=Math.cos(36.4*Math.PI/180),s=Math.sin(36.4*Math.PI/180)
const pos=([u,v,h])=>[65+c*u+s*v,h-35,4+s*u-c*v]
const shot=(eye,target,fov)=>({eye:pos(eye),target:pos(target),fov})
const views={
 Street:shot([155.1,-16,39],[155.8,-3.4,43.9],61),
 Soffit:shot([155.3,-6.6,39.0],[155.9,2.8,41.9],55),
 Back:shot([154.9,22.7,38.88],[156,9.8,44.3],61),
 Grille:shot([155.4,13.14,38.92],[155.82,10.5,45.1],63),
 Access:shot([160.5,19.4,38.76],[162.85,10.5,39.12],43),
 Parking:shot([146,75,38.9],[155.32,54.8,45.84],60),
 Corner:shot([94,74,38.62],[113,54.6,46.7],58),
 OuterDoor:shot([154.34,61.72,38.92],[155.23,54.7,39.34],51),
 CourtDoor:shot([154.9,32.1,38.88],[155.45,39.3,39.83],53),
 Garden:shot([60,25,38.64],[86,25,42.6],42),
 Link:shot([141.2,33.16,38.85],[96,33.6,41.13],28),
 Rack:shot([148,25,38.91],[167.65,25,41.82],47),
 Inside:shot([90,33.2,38.36],[99,33.4,38.82],62),
 East:shot([202,3,39.2],[178,10.4,46],56)
}
views.Garden.clean=true
for(let i=0;i<6;i++)views['Move'+i]=shot([154.72+i*.32,-9+i*2,38.94],[155.86,5+i*1.3,41.38],62)
fs.writeFileSync('cameras.json',JSON.stringify(views,null,2))
require(dep+'/esbuild').buildSync({entryPoints:['src/compare.js'],bundle:true,nodePaths:[dep],outfile:'.work/app.js'})
;(async()=>{
const b=await chromium.launch({executablePath:process.env.CHROME||process.env.HOME+'/Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell',args:['--enable-unsafe-swiftshader','--use-angle=swiftshader']})
try{
const files={host,prior:'../round-3/model.glb',new:'model.glb'}
const p=await b.newPage({offline:true});p.on('pageerror',console.error)
await p.route('http://local/**',rt=>{let f=rt.request().url().split('/').pop();return rt.fulfill(f?{path:files[f]}:{contentType:'text/html',body:'<body></body>'})})
await p.goto('http://local/');await p.addScriptTag({path:'.work/app.js'})
for(let rev of ['prior','new']){
 await p.evaluate(id=>window.load(id),rev)
 for(let [name,c] of Object.entries(views)){

  if(process.argv.length>2&&!process.argv.slice(2).includes(name))continue; const base64=await p.evaluate(cam=>window.preview(cam),c)
  fs.writeFileSync('previews/'+name+'-'+rev+'.jpg',Buffer.from(base64,'base64'))
  console.log(name,rev)
 }
}
}finally{await b.close()}
})().catch(e=>{console.error(e.message.slice(0,400));process.exitCode=1})
