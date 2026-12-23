// Serve a frozen manifest on IPv4 loopback. Never resolve request text as a path.
const fs=require('node:fs'),path=require('node:path'),http=require('node:http'),z=require('node:zlib'),crypto=require('node:crypto')
const root=path.resolve(__dirname,'../out'),hash=b=>crypto.createHash('sha256').update(b).digest('hex')
function serve(){
 const files=new Map()
 const brDir=path.resolve(__dirname,'../cache/br')
 const packed=fs.existsSync(brDir+'/index.json')?JSON.parse(fs.readFileSync(brDir+'/index.json')):{}
 function allow(name,digest=null){
  const file=path.join(root,name)
  if(fs.realpathSync(file)!==file||!fs.statSync(file).isFile())throw Error('invalid exchange')
  const asset=name.startsWith('assets/')
  const body=asset?null:fs.readFileSync(file)
  if(body&&digest&&digest!==hash(body))throw Error('incomplete build '+name)
  files.set('/'+name,{file,body,asset,digest:digest||hash(body),ext:name.split('.').pop()})
 }
 allow('manifest.json')
 const manifest=files.get('/manifest.json'),m=JSON.parse(manifest.body)
 for(const name of ['index.html','style.css','catalog.js','view.js','search.json','runtime.json'])allow(name,m.files[name])
 for(const a of [...m.assets,...(m.comparison||[])]){
  if(!/^assets\/[0-9a-f]{64}\.(glb|bin)$/.test(a.path)||a.path.slice(7,71)!==a.sha256)throw Error('unexpected asset path')
  allow(a.path,a.sha256)
 }
 // Separate read-only review gallery. No arbitrary paths or source folders.
 const review=new Map([['/compare/','index.html'],['/compare/gallery.css','gallery.css'],['/compare/gallery.js','gallery.js']])
 for(const i of ['3834','3133','6290','8320','4160'])for(const k of ['entry','arrival','patio','side','before']){
  review.set('/compare/'+i+'-'+k+'.jpg',i+'-'+k+'.jpg')
 }
 const mime={jpg:'image/jpeg',glb:'model/gltf-binary',bin:'application/octet-stream',html:'text/html; charset=utf-8',json:'application/json',css:'text/css',js:'text/javascript'}
 return http.createServer((req,res)=>{
  if(!['localhost:4315','127.0.0.1:4315'].includes(req.headers.host))return res.writeHead(403).end()
  if(!['GET','HEAD'].includes(req.method))return res.writeHead(405).end()
  const p=req.url.split('?')[0],f=files.get(p==='/'?'/index.html':p)
  if(review.has(p)){
   const dir=path.join(root,'../compare'),name=review.get(p),file=path.join(dir,name)
   if(!fs.existsSync(file)||fs.realpathSync(file)!==file)return res.writeHead(404).end()
   const body=fs.readFileSync(file)
   res.writeHead(200,{'Content-Type':mime[name.split('.').at(-1)],'Cache-Control':'no-store','Content-Security-Policy':"default-src 'self'; base-uri 'none'; frame-ancestors 'none'"})
   return res.end(req.method==='HEAD'?undefined:body)
  }
  if(!f)return res.writeHead(404).end()
  const zip=/\bgzip\b/.test(req.headers['accept-encoding']||'')&&!/gzip\s*;\s*q=0(?:\.0*)?(?:,|$)/.test(req.headers['accept-encoding']||'')
  const headers={'Content-Type':mime[f.ext],'X-RuLive-Manifest':manifest.digest,'X-Content-SHA256':f.digest,'Vary':'Accept-Encoding','Cache-Control':f.asset?'private,max-age=31536000,immutable':'no-store','X-Content-Type-Options':'nosniff','Cross-Origin-Resource-Policy':'same-origin','Content-Security-Policy':"default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' blob: data:; connect-src 'self' blob:; base-uri 'none'; frame-ancestors 'none'"}
  if(zip)headers['Content-Encoding']='gzip'
  try{
   if(f.asset&&fs.realpathSync(f.file)!==f.file)throw Error()
   const b=f.body||fs.readFileSync(f.file)
   if(f.asset&&hash(b)!==f.digest)throw Error()
   const send=body=>{if(!res.destroyed){res.writeHead(200,{...headers,'Content-Length':body.length});res.end(req.method==='HEAD'?undefined:body)}}
   if(packed[f.digest]&&/\bbr\b/.test(req.headers['accept-encoding']||'')&&!/br\s*;\s*q=0(?:\.0*)?(?:,|$)/.test(req.headers['accept-encoding'])){
    const file=brDir+'/'+f.digest+'.br'
    if(fs.existsSync(file)&&fs.realpathSync(file)===file){
     const compressed=fs.readFileSync(file)
     if(hash(compressed)===packed[f.digest]){headers['Content-Encoding']='br';return send(compressed)}
    }
   }
   if(zip)z.gzip(b,{level:3},(e,data)=>e?res.destroy():send(data));else send(b)
  }catch{res.writeHead(409).end()}
 }).listen(4315,'127.0.0.1',()=>console.log('http://127.0.0.1:4315/?campus=busch&building=3834',m.version,manifest.digest))
}
module.exports=serve
if(require.main===module)serve()
