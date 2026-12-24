// Real 3D delivery check across five campuses, preserving the default LOD policy.
const {fs,launch,url,m,build,base}=require('./common.cjs'),V=require('../engine/volumes.json'),rt=require('../../master-round-11-5/out/runtime.json')
const rows=m.assets.filter(a=>a.lod===0&&V[a.id]).sort((a,b)=>a.cells[0].localeCompare(b.cells[0]))
const wanted=new Set(rows.map(a=>a.id)),seen=new Map(),errors=[],spots=[]
const hashes=new Map(m.assets.map(a=>[a.id+'@'+a.lod,a.sha256]))
function save(){fs.writeFileSync('proof/'+build+'/sweep.json',JSON.stringify({build,seen:[...seen],spots,errors,missing:[...wanted]}))}
launch(async b=>{
 const p=await b.newPage({viewport:{width:1440,height:860}})
 p.on('pageerror',e=>errors.push(e.message))
 p.on('response',r=>{if(r.url().startsWith('http')&&(r.status()>=400||r.headers()['x-rulive-build']!==build))errors.push([r.status(),r.url()])})
 for(const [campus,[,,id]] of Object.entries(rt.centers)){
  await p.goto(url+'/?building='+id+'&campus='+campus+'&mode=3d')
  await p.waitForFunction(id=>document.querySelector('iframe')?.contentWindow?.RUN?.snapshot().selected===id,id)
  for(const a of rows){
   if(!wanted.has(a.id)||(a.campus||'douglass')!==campus)continue
   const [x,z,X,Z,lo,hi]=V[a.id],f=[(x+X)/2-155235,(lo+hi)/2,187849-(z+Z)/2]
   await p.evaluate(f=>document.querySelector('iframe').contentWindow.RUN.camera([f[0]+23,f[1]+159,f[2]+116],f),f)
   await p.waitForTimeout(125)
   await p.waitForFunction(()=>{const s=document.querySelector('iframe').contentWindow.RUN.snapshot();return !s.busy&&s.readyAt!=null})
   await p.waitForTimeout(65)
   const s=await p.evaluate(()=>document.querySelector('iframe').contentWindow.RUN.snapshot())
   if(!s.identity||s.hash!==base||s.errors.length)errors.push([a.id,'scene',s.errors])
   for(const [key,l] of s.drawn){
    if(!V[key])continue
    const h=s.liveHashes.find(v=>v[0]===key)?.[1]
    if(h!==hashes.get(key+'@'+l)||s.roots.filter(v=>v===key).length!==1)errors.push([key,l,'hash or duplicate'])
    else{seen.set(key,{lod:l,h});wanted.delete(key)}
   }
   spots.push({campus,key:a.id,eye:s.position,submitted:s.drawn.length})
   save()
  }
  console.log(campus,spots.length,seen.size,errors.length)
 }
 if(wanted.size||errors.length)throw Error('review sweep results')
}).catch(e=>{console.error(e);process.exitCode=1}).finally(save)
