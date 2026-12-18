const path=require('path'),fs=require('fs'),crypto=require('crypto')
const dep=path.resolve('../../../../master-round-5/node_modules')
const {chromium}=require(dep+'/playwright-core')
const host='../../../../master-round-7-combined/assets/Livingston.glb'
const sha=f=>crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex')
const log=JSON.parse(fs.readFileSync('../../../../master-round-7-combined/assets/assembly.json'))
if(sha(host)!==log.sha256||sha('../model.glb')!==log.files.RUL_TILLETT.sha256)throw Error('Host mismatch')
const pos=([u,v,z])=>[197.249527+.81903635*u+.57374162*v,z-35,358.6853+.57374162*u-.81903635*v]
const local=(eye,target,fov,study)=>({eye:pos(eye),target:pos(target),fov,study})
// Match the framing of the north-side tower corner. No image data is loaded.
const frame=(u,v,h,heading,elevation,focal)=>{
 const d=heading*Math.PI/180
 return local([u,v,h],[u+10*Math.sin(d),v-10*Math.cos(d),h+10*Math.tan(elevation*Math.PI/180)],2*Math.atan(1115/focal)*180/Math.PI)
}
const view=frame(5.6,15.25,38.61,37.4,2.75,1760)
view.width=2304
view.height=1338
fs.mkdirSync('.work',{recursive:true})
fs.mkdirSync('previews',{recursive:true})
fs.writeFileSync('previews/TowerAngle.json',JSON.stringify(view,null,2)+'\n')
require(dep+'/esbuild').buildSync({entryPoints:['src/compare.js'],bundle:true,nodePaths:[dep],outfile:'.work/app.js'})
;(async()=>{
const b=await chromium.launch({executablePath:process.env.CHROME||process.env.HOME+'/Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell',args:['--enable-unsafe-swiftshader','--use-angle=swiftshader']})
const files={host,new:'model.glb'}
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
await p.evaluate(({width,height})=>window.setMatchedFrame(width,height),view)
await p.evaluate(()=>window.load('new'))
const base64=await p.evaluate(cam=>window.preview(cam),view)
fs.writeFileSync('previews/TowerAngle.jpg',Buffer.from(base64,'base64'))
}finally{server.close();await b.close()}
})().catch(e=>{console.error(e.message.slice(0,400));process.exitCode=1})
