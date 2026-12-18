// Serve only the viewer and the registered GLBs on loopback. Never expose the project tree.
const fs=require('node:fs'),http=require('node:http'),path=require('node:path')
process.chdir(__dirname)
const types={html:'text/html; charset=utf-8',js:'text/javascript; charset=utf-8',css:'text/css',json:'application/json',glb:'model/gltf-binary',svg:'image/svg+xml'}
const port=Number(process.env.PORT||4177)
function versions(){
 return JSON.parse(fs.readFileSync('releases.json')).map(({id,name,directory,bridge})=>{
  const file='../'+directory+'/assets/Livingston.glb'
  const other='../'+bridge+'/assets/Bridge-study.glb'
  const stamp=f=>{const st=fs.statSync(f);return st.size+'-'+Math.floor(st.mtimeMs)}
  return {id,name,file,other,revision:stamp(file)+'-'+stamp(other)}
 })
}
const server=http.createServer((req,res)=>{
 try{
  if(!['GET','HEAD'].includes(req.method))return res.writeHead(405).end()
  const p=new URL(req.url,'http://localhost').pathname
  res.setHeader('Cache-Control','no-store')
  res.setHeader('X-Content-Type-Options','nosniff')
  if(p==='/versions'){
   res.setHeader('Content-Type',types.json)
   return res.end(JSON.stringify(versions().map(({id,name,revision})=>({id,name,revision}))))
  }
  let file
  if(['/', '/index.html','/style.css','/places.json','/icon.svg'].includes(p))file='public'+(p==='/'?'/index.html':p)
  if(p==='/app.js')file='build/app.js'
  const match=p.match(/^\/model\/([a-zA-Z0-9_-]+)\/(campus|bridge)\.glb$/)
  if(match)file=versions().find(v=>v.id===match[1])?.[match[2]==='campus'?'file':'other']
  if(!file)return res.writeHead(404).end()
  const {size}=fs.statSync(file)
  res.setHeader('Content-Type',types[file.split('.').pop()])
  res.setHeader('Content-Length',size)
  if(req.method==='HEAD')return res.end()
  const stream=fs.createReadStream(file)
  stream.on('error',()=>res.destroy());res.on('close',()=>stream.destroy());stream.pipe(res)
 }catch(err){console.error(err.message);res.writeHead(500).end('Local asset unavailable')}
})
server.listen(port,'127.0.0.1',()=>console.log('RuLive  http://127.0.0.1:'+port))
