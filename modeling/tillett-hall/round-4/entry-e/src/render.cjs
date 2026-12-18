const path=require('path'),fs=require('fs'),crypto=require('crypto')
const dep=path.resolve('../../../../master-round-5/node_modules')
const {chromium}=require(dep+'/playwright-core')
const host='../../../../master-round-7-combined/assets/Livingston.glb'
const sha=f=>crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex')
const log=JSON.parse(fs.readFileSync('../../../../master-round-7-combined/assets/assembly.json'))
if(sha(host)!==log.sha256||sha('../model.glb')!==log.files.RUL_TILLETT.sha256)throw Error('Host mismatch')
const cams=JSON.parse(fs.readFileSync('../../../round-6/follow-up/cameras.json'))
const pos=([u,v,z])=>[197.249527+.81903635*u+.57374162*v,z-35,358.6853+.57374162*u-.81903635*v]
const local=(eye,target,fov,study)=>({eye:pos(eye),target:pos(target),fov,study})
const views={
 Steps:local([-14.4,-8.9,37.88],[.28,-10,42.85],63),
 Approach:local([-5.5,-8.85,38.04],[14.45,-9.13,38.49],51),
 Threshold:local([2.34,-8.67,38.06],[12.35,-11.13,38.23],54),
 Left:local([12.07,-8.78,38.05],[12.07,3,37.8],65),
 Ahead:local([12.07,-8.78,38.05],[29,-8.78,37.45],65),
 Portico:local([7.82,-7.25,38.05],[16.4,-11.36,38.21],61),
 Plaque:local([11.36,-8.02,38.05],[12.21,-12.40,38.04],54),
 Reverse:local([20.8,-9.1,38.05],[10.72,-9.20,38.27],59),
 Return:local([-24,-9.3,38],[0,-10.45,45],48),
 Carr:cams['4146-Carr'],
 Circle:local([96,-32.75,38.05],[68,-26.2,39.93],45),
 Signed:local([77.5,-20.1,38.02],[67.5,-24.45,38.9],49)
}
for(let i=0;i<=16;i++){
 let turn=Math.max(0,(i-11)/5)
 views['Move'+i]=local([-3.05+Math.min(i,12)*1.24,-8.81-.79*turn,38.03],[22-9.85*turn,-9.1-3.23*turn,38.15],62)
}
fs.writeFileSync('cameras.json',JSON.stringify(views,null,2))
require(dep+'/esbuild').buildSync({entryPoints:['src/compare.js'],bundle:true,nodePaths:[dep],outfile:'.work/app.js'})
;(async()=>{
const b=await chromium.launch({executablePath:process.env.CHROME||process.env.HOME+'/Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell',args:['--enable-unsafe-swiftshader','--use-angle=swiftshader']})
const files={host,prior:'../model.glb',new:'model.glb'}
const server=require('http').createServer((req,res)=>{
 const f=req.url.slice(1)
 if(!f)return res.end('<html><body></body></html>')
 if(!Object.hasOwn(files,f)){res.writeHead(404);return res.end()}
 res.writeHead(200,{'Content-Length':fs.statSync(files[f]).size,'Content-Type':'model/gltf-binary'})
 fs.createReadStream(files[f]).pipe(res)
})
try{
await new Promise(ok=>server.listen(0,'127.0.0.1',ok))
const p=await b.newPage();p.on('pageerror',console.error);p.on('crash',()=>{console.error('renderer exited');b.close()})
await p.goto('http://127.0.0.1:'+server.address().port+'/');await p.addScriptTag({path:'.work/app.js'})
for(let rev of ['prior','new']){
 await p.evaluate(id=>window.load(id),rev)
 for(let [name,c] of Object.entries(views)){
  if(rev==='prior' && (['Portico','Plaque','Left','Ahead'].includes(name) || (name.startsWith('Move') && Number(name.slice(4))>6)))continue;
  if(process.argv.length>2&&!process.argv.slice(2).includes(name))continue; const base64=await p.evaluate(cam=>window.preview(cam),c)
  fs.writeFileSync('previews/'+name+'-'+rev+'.jpg',Buffer.from(base64,'base64'))
  console.log(name,rev)
 }
}
}finally{server.close();await b.close()}
})().catch(e=>{console.error(e.message.slice(0,400));process.exitCode=1})
