const fs=require('fs'),http=require('http'),crypto=require('crypto'),assert=require('assert/strict'),cp=require('child_process')
process.chdir(__dirname)
const {chromium}=require('./tools/playwright-core'),capture=process.argv.includes('--capture'),build='b53a32eb76ae'
const write=(file,data)=>fs.writeFileSync(file,JSON.stringify(data,null,2)+'\n')
const sha=bytes=>crypto.createHash('sha256').update(bytes).digest('hex')
const info=(...args)=>cp.execFileSync(args[0],args.slice(1),{encoding:'utf8'}).trim()
const inventory=capture?{}:require('./files.json'),errors=[],pending=[]
const server=http.createServer((req,res)=>{
 const u=req.url.split('?')[0]
 if(req.headers.host!==server.address().address+':'+server.address().port || req.method!=='GET')return res.writeHead(403).end()
 if(capture){
  const headers={'accept-encoding':req.headers['accept-encoding']||'gzip'}
  const promise=new Promise((ok,fail)=>{
   http.get('http://127.0.0.1:4325'+req.url,{headers},r=>{
    const buf=[];r.on('data',x=>buf.push(x));r.on('end',()=>{
     if(r.statusCode!==200||r.headers['x-rulive-build']!==build){errors.push([u,r.statusCode]);res.writeHead(502).end();return ok()}
     const raw=Buffer.concat(buf),hash=sha(raw),h={...r.headers}
     for(const k of ['connection','date','keep-alive'])delete h[k]
     inventory[u]={hash,h}
     fs.writeFileSync('assets/'+hash,raw)
     res.writeHead(200,h).end(raw);ok()
    })
   }).on('error',fail)
  })
  pending.push(promise)
  return
 }
 const f=Object.hasOwn(inventory,u)&&inventory[u]
 if(!f){errors.push(u);return res.writeHead(404).end()}
 res.writeHead(200,f.h).end(fs.readFileSync('assets/'+f.hash))
})
const round=n=>Math.round(n*10)/10
const run=async()=>{
 if(!capture)for(const {hash,h} of Object.values(inventory)){
  assert.equal(h['x-rulive-build'],build)
  assert.equal(sha(fs.readFileSync('assets/'+hash)),hash)
 }
 await new Promise(ok=>server.listen(0,'127.0.0.1',ok))
 const url='http://127.0.0.1:'+server.address().port+'/'
 const b=await chromium.launch({executablePath:__dirname+'/tools/browser/chrome-headless-shell',args:['--use-gl=angle','--use-angle=metal']})
 try{
 const hw={chip:info('sysctl','-n','machdep.cpu.brand_string'),model:info('sysctl','-n','hw.model'),cpu:+info('sysctl','-n','hw.physicalcpu'),ramGB:+info('sysctl','-n','hw.memsize')/2**30,os:info('sw_vers','-productVersion'),power:info('pmset','-g','batt').split('\n')[0],lowPower:info('pmset','-g').split('\n').find(t=>t.includes('lowpowermode'))?.trim(),gpuCores:info('system_profiler','SPDisplaysDataType').match(/Total Number of Cores: (\d+)/)?.[1]}
 const results={build,at:new Date().toISOString(),hw,browser:b.version(),viewport:[1440,860],dpr:1.5,runs:[],motion:{}}
 console.log(hw)
 const fresh=async()=>{
  const p=await b.newPage({viewport:{width:1440,height:860},deviceScaleFactor:1.5})
  if(capture){p.on('console',m=>{if(['error','warning'].includes(m.type()))console.log(m.text().slice(0,160))});p.on('response',r=>console.log(r.status(),new URL(r.url()).pathname.slice(0,50)));p.on('pageerror',e=>console.log(e.message))}
  p.on('pageerror',e=>errors.push(e.message))
  p.on('response',r=>{if(r.status()>=400)errors.push([r.status(),r.url()])})
  return p
 }
 async function ready(p,id,start=0){
  const s=await p.evaluate(async({id,start})=>{
   const raf=()=>new Promise(f=>requestAnimationFrame(f))
   let ok=0,first
   while(performance.now()-start<30000){
    await raf()
    const w=document.querySelector('iframe')?.contentWindow,run=w?.RUN
    if(!run)continue
    const s=run.snapshot()
    if(s.errors.length) throw Error(JSON.stringify(s.errors))
    const lod=s.drawn.find(x=>x[0]==='building:'+id)?.[1]
    if(s.selected!==id||lod==null){ok=0;continue}
    first??=performance.now()-start
    if(s.busy||s.readyAt==null){ok=0;continue}
    if(++ok<3)continue
    const ms=performance.now()-start
    const canvas=w.document.querySelector('#scene'),gl=canvas.getContext('webgl2'),ext=gl.getExtension('WEBGL_debug_renderer_info')
    return {ms:Math.round(ms),first:Math.round(first),lod,hash:s.liveHashes.find(x=>x[0]==='building:'+id)?.[1],calls:s.calls,triangles:s.triangles,drawBuffer:[canvas.width,canvas.height],gpu:ext&&gl.getParameter(ext.UNMASKED_RENDERER_WEBGL),mode:s.mode,position:s.position,identity:s.identity}
   }
   throw Error('Timeout '+id)
  },{id,start})
  assert(s.identity&&s.hash)
  assert(!/swiftshader|llvmpipe/i.test(s.gpu||''),'Software renderer')
  return s
 }
 async function walk(p,id){
  const snap=reset=>p.evaluate(reset=>{const r=document.querySelector('iframe').contentWindow.RUN;if(reset)r.resetFrames();const s=r.snapshot();return {position:s.position,stats:s.timing,errors:s.errors,triangles:s.triangles}},reset)
  const a=await snap(true),path=[]
  for(let key of (id==='3834'?['s','w']:['w','s'])){
   await p.keyboard.down(key);await p.waitForTimeout(3400);await p.keyboard.up(key)
   path.push(await snap(false))
  }
  const last=path[1],d=path.map((t,i)=>round(Math.hypot(...[0,2].map(k=>t.position[k]-(i?path[0]:a).position[k]))))
  assert(d.every(v=>v>0.2)&&last.stats.frames>10&&path.every(t=>!t.errors.length),JSON.stringify(path))
  return {...last.stats,distances:d,path}
 }
 for(let i=0;i<(capture?1:3);i++){
  const r={}
  let p=await fresh()
  await p.goto(url,{waitUntil:'commit'})
  r.map=await p.evaluate(async()=>{
   const frame=()=>new Promise(f=>requestAnimationFrame(f))
   while(!document.querySelector('canvas[data-campus="livingston"]')){if(performance.now()>15000)throw Error('map');await frame()}
   await frame();return Math.round(performance.now())
  })
  await p.waitForTimeout(400)
  const t=await p.evaluate(()=>{const t=performance.now();document.querySelectorAll('.ra-modes button')[1].click();return t})
  r.student=await ready(p,'4160',t)
  const t2=await p.evaluate(()=>{const t=performance.now();app.dispatch({type:'select',patch:{buildingId:'4176',mode:'3d',shot:null}});return t})
  r.dining=await ready(p,'4176',t2)
  await p.close()
  for(const [id,shot] of [['4160',2],['3834',17]]){
   p=await fresh()
   await p.goto(url+'?building='+id+'&mode=walk&shot='+shot,{waitUntil:'commit'})
   r[id]=await ready(p,id)
   assert.equal(r[id].lod,2)
   if(i===(capture?0:2)){
    results.motion[id]=await walk(p,id)
    console.log('Walk',id,results.motion[id].fps,results.motion[id].ms95)
   }
   await p.close()
  }
  console.log('Trial',i+1,r.map,r.student.ms,r.dining.ms,r['4160'].ms,r['3834'].ms)
  results.runs.push(r)
 }
 await Promise.all(pending)
 assert.deepEqual(errors,[])
 if(capture){write('files.json',inventory);console.log('Frozen',Object.keys(inventory).length);return}
 const median=f=>results.runs.map(f).sort((a,b)=>a-b)[1]
 results.median={map:median(t=>t.map),...Object.fromEntries(['student','dining','4160','3834'].map(k=>[k,median(t=>t[k].ms)]))}
 const dest='result-'+Date.now()+'.json'
 write(dest,results); console.log(dest,results.median,results.runs[0].student.gpu)
 if(fs.existsSync('report.cjs'))require('./report.cjs')(results,dest)
 } finally{await b.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1}).finally(()=>server.close())
