const fs=require('fs'),http=require('http'),crypto=require('crypto'),z=require('zlib'),path=require('path'),os=require('os')
process.chdir(__dirname)
const read=fs.readFileSync,hash=b=>crypto.createHash('sha256').update(b).digest('hex'),base=path.resolve('../master-round-11-5/out'),receipt=require('./proof/master.json'),build=hash(read('proof/master.json')).slice(0,12)
const packed=require('../master-round-11-5/cache/br/index.json'),files=new Map()
function allow(url,file,digest,asset=false,body=null){
 if(file&&fs.realpathSync(file)!==path.resolve(file))throw Error('Invalid file')
 if(!asset)body??=read(file)
 if(body&&digest&&hash(body)!==digest)throw Error('Rebuild first '+url)
 files.set(url,{file,digest:digest||hash(body),body,asset,ext:url==='/'?'html':url.split('.').at(-1)})
}
if(hash(read('server.cjs'))!==receipt.server)throw Error('Rebuild first')
allow('/manifest.json','manifest.json',receipt.baseline)
const m=JSON.parse(files.get('/manifest.json').body)
for(const name of ['search.json','runtime.json'])allow('/'+name,base+'/'+name,m.files[name])
for(const [name,h] of Object.entries(receipt.maps))allow('/modules/MAP/map/'+name,'../master-round-12-5/cache/map/'+name,h)
for(const [f,h] of Object.entries(receipt.files))if(!f.startsWith('modules/MAP/map/'))allow(f==='cache/view.js'?'/view.js':'/'+f,f,h)
allow('/',null,null,false,Buffer.from(files.get('/modules/APP/index.html').body.toString().replaceAll('"./host.','"/modules/APP/host.')))
allow('/peers.json',null,null,false,Buffer.from(JSON.stringify({REG:true,WAY:true,MAP:true,FOOD:true,BUS:true})))
for(const a of [...m.assets,...m.comparison,...Object.values(receipt.mobile),...Object.values(receipt.landmarks)]){
 if(!/^assets\/[a-f0-9]{64}\.(glb|bin)$/.test(a.path)||a.path.slice(7,71)!==a.sha256)throw Error('bad manifest')
 allow('/'+a.path,(a.unchangedViews||a.sourceHash)?'../master-round-12-5/cache/'+path.basename(a.path):receipt.variants[a.sha256]?a.path:base+'/'+a.path,a.sha256,true)
}
const mime={mjs:'text/javascript',js:'text/javascript',css:'text/css',html:'text/html; charset=utf-8',webp:'image/webp',png:'image/png',jpg:'image/jpeg',json:'application/json',glb:'model/gltf-binary',bin:'application/octet-stream'}
const port=4335,local='127.0.0.1'
const wifi=os.networkInterfaces().en0?.find(i=>i.family==='IPv4'&&/^(10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.)/.test(i.address))
const token=crypto.randomBytes(24).toString('base64url'),cookie='ru135='+token
const address='http://'+local+':'+port+'/'
const gzip=new Map()
function serve(ip){
 const loop=ip===local
 return http.createServer(async(req,res)=>{
  const end=n=>res.writeHead(n).end()
  res.setHeader('Cache-Control','no-store')
  res.setHeader('Referrer-Policy','no-referrer')
  res.setHeader('X-RuLive-Build',build)
  if(req.headers.host!==ip+':'+port&&!(loop&&req.headers.host==='localhost:'+port))return end(403)
  if(!['GET','HEAD'].includes(req.method))return end(405)
  const u=req.url.split('?')[0]
  if(!loop){
   if(!req.socket.remoteAddress.split('.').every((v,i)=>((v^ip.split('.')[i])&wifi.netmask.split('.')[i])===0))return end(403)
   if(u==='/join/'+token)return res.writeHead(303,{'Set-Cookie':cookie+'; HttpOnly; SameSite=Lax; Path=/','Location':'/'}).end()
   if(!req.headers.cookie?.split(/; */).includes(cookie))return end(403)
  }
  const f=files.get(u)
  if(!f)return end(404)
  const stable=/^\/(?:manifest|runtime|search)\.json$/.test(u)||u.startsWith('/modules/MAP/map/')
  if(stable&&req.headers['if-none-match']==='"'+f.digest+'"')return res.writeHead(304,{'Cache-Control':'private,no-cache','ETag':'"'+f.digest+'"'}).end()
  const h={'Content-Type':mime[f.ext],'X-RuLive-Manifest':receipt.baseline,'X-Content-SHA256':f.digest,'Vary':'Accept-Encoding','Cache-Control':f.asset?'private,max-age=31536000,immutable':'no-store','X-Content-Type-Options':'nosniff','Cross-Origin-Resource-Policy':'same-origin','Content-Security-Policy':"default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' blob: data:; connect-src 'self' blob:; base-uri 'none'; frame-ancestors 'self'; object-src 'none'",'Permissions-Policy':'geolocation=(), camera=(), microphone=()'}
  try{
   if(stable){h['Cache-Control']='private,no-cache';h['ETag']='"'+f.digest+'"'}
   if(f.asset&&fs.realpathSync(f.file)!==path.resolve(f.file))throw Error()
   const b=f.body||read(f.file)
   if(f.asset&&hash(b)!==f.digest)throw Error()
   const enc=req.headers['accept-encoding']||''
   let body=b
   if(packed[f.digest]&&/\bbr\b/.test(enc)){
    const br=read(base+'/../cache/br/'+f.digest+'.br')
    if(hash(br)===packed[f.digest]){h['Content-Encoding']='br';body=br}
   }
   if(body===b&&/\bgzip\b/.test(enc)&&b.length>360&&!['jpg','webp'].includes(f.ext)){
    h['Content-Encoding']='gzip'
    body=gzip.get(f.digest)||await require('util').promisify(z.gzip)(b,{level:5})
    if(gzip.size>=128)gzip.delete(gzip.keys().next().value)
    gzip.set(f.digest,body)
   }
   if(!res.destroyed)res.writeHead(200,{...h,'Content-Length':body.length}).end(req.method==='HEAD'?undefined:body)
  }catch{end(409)}
 }).listen(port,ip)
}
serve(local).once('listening',()=>{
 console.log(address,build)
 if(wifi)serve(wifi.address).once('listening',async()=>{
  const link='http://'+wifi.address+':'+port+'/join/'+token
  fs.writeFileSync('phone.url',link,{mode:0o600})
  await require('../master-round-12-5/vendor/node_modules/qrcode').toFile('phone.png',link,{width:344,margin:4})
  fs.chmodSync('phone.png',0o600);console.log('LAN ready',wifi.address)
 })
})
