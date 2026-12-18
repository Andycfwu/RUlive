const path=require('path'),fs=require('fs'),crypto=require('crypto')
const dep=path.resolve('../../../../master-round-5/node_modules')
const {chromium}=require(dep+'/playwright-core')
const host='../../../../master-round-7-combined/assets/Livingston.glb'
const sha=f=>crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex')
const log=JSON.parse(fs.readFileSync('../../../../master-round-7-combined/assets/assembly.json'))
if(sha(host)!==log.sha256||sha('../model.glb')!==log.files.RUL_TILLETT.sha256)throw Error('Host mismatch')
const view=JSON.parse(fs.readFileSync('../entry-e/previews/TowerAngle.json'))
fs.mkdirSync('.work',{recursive:true})
fs.mkdirSync('previews',{recursive:true})
fs.writeFileSync('previews/TowerAngle.json',JSON.stringify(view,null,2)+'\n')
require(dep+'/esbuild').buildSync({entryPoints:['src/compare.js'],bundle:true,nodePaths:[dep],outfile:'.work/app.js'})
;(async()=>{
const b=await chromium.launch({executablePath:process.env.CHROME||process.env.HOME+'/Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell',args:['--enable-unsafe-swiftshader','--use-angle=swiftshader']})
const files={host,prior:'../entry-e/model.glb',new:'model.glb'}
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
const cams=JSON.parse(fs.readFileSync('../entry-e/cameras.json'))
const shot=async(name,c)=>{
 const b64=await p.evaluate(cam=>window.preview(cam),c)
 fs.writeFileSync('previews/'+name+'.jpg',Buffer.from(b64,'base64'))
}
const shots=['Approach','Portico','Left','Reverse']
for(const rev of ['prior','new']){
 await p.evaluate(id=>window.load(id),rev)
 await p.evaluate(()=>window.setMatchedFrame(1024,640))
 for(const name of shots)await shot(name+'-'+rev,cams[name])
}
await p.evaluate(({width,height})=>window.setMatchedFrame(width,height),view)
const base64=await p.evaluate(cam=>window.preview(cam),view)
fs.writeFileSync('previews/Bare.jpg',Buffer.from(base64,'base64'))
const report=await p.evaluate(()=>window.overlay())
fs.writeFileSync('studies/meshes.json',JSON.stringify(report,null,2))
const site=await p.evaluate(cam=>window.preview(cam),view)
fs.writeFileSync('previews/TowerAngle.jpg',Buffer.from(site,'base64'))
await p.evaluate(()=>window.setMatchedFrame(1024,640))
await shot('LeftStudy',cams.Left)
await shot('UnderStudy',cams.Portico)
}finally{server.close();await b.close()}
})().catch(e=>{console.error(e.message.slice(0,400));process.exitCode=1})
