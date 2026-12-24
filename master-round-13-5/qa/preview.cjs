const {launch}=require('../preview-test.cjs'),fs=require('fs'),assert=require('node:assert/strict')
const {url,build,m}=require('./common.cjs')
const dir='proof/'+build+'/'
fs.mkdirSync(dir,{recursive:true})
const checks=[],phone=process.argv.includes('phone'),wk=phone&&!process.argv.includes('chrome')
const ids=['4152','3880','3000','6432','8313','4140','6024','3123','3749','8307','4136','4137','4138','4139','4144']
const shots=require('../proof/poses.json')
async function test(){
 const b=await launch(wk)
 try{
 const w=phone?390:1440,p=await b.newPage({viewport:{width:w,height:phone?844:860},isMobile:phone,hasTouch:phone,deviceScaleFactor:phone?2:1})
 const errors=[],net=[]
 p.on('pageerror',e=>errors.push(e.message))
 p.on('response',r=>{if(r.url().startsWith('http')){net.push(+r.headers()['content-length']||0);if(r.status()>=400||r.status()===200&&r.headers()['x-rulive-build']!==build)errors.push([r.status(),new URL(r.url()).pathname.slice(0,6)])}})
 if(phone)await p.goto(fs.readFileSync('phone.url','utf8'))
 const prefix=wk?'webkit':phone?'phone':'mac'
 for(const id of ids){
  const poses=shots.filter(v=>v.id===id&&v.w===w&&(['mid','grade'].includes(v.tag)||v.tag==='reverse'&&['4140','3123','6024','3880'].includes(id)))
  if(phone&&ids.indexOf(id)>7)continue
  const first=ids.indexOf(id)<8
  for(const pose of [...(first?[null]:[]),...poses]){
   const target=pose?.selected||id,key='building:'+id,name=prefix+'-'+id+'-'+(pose?.tag||'app')
   net.splice(0)
   if(!pose||!p.url().includes('building='+target)){
    await p.goto(url.replace('127.0.0.1',phone?new URL(fs.readFileSync('phone.url','utf8')).hostname:'127.0.0.1')+'/?mode=3d&building='+target)
    await p.waitForFunction(t=>document.querySelector('iframe')?.contentWindow?.RUN?.snapshot().selected===t,target)
   }
   if(pose)await p.evaluate(v=>document.querySelector('iframe').contentWindow.RUN.camera(...v),pose.requested)
   await p.waitForTimeout(220)
   await p.waitForFunction(t=>{const s=document.querySelector('iframe')?.contentWindow?.RUN?.snapshot();return s?.selected===t&&!s.busy&&s.readyAt!=null},target)
   await p.waitForTimeout(220)
   const s=await p.evaluate(()=>document.querySelector('iframe').contentWindow.RUN.snapshot())
   const lod=s.drawn.find(x=>x[0]===key)?.[1],hash=s.liveHashes.find(x=>x[0]===key)?.[1],expected=m.assets.find(x=>x.id===key&&x.lod===lod)?.sha256
   const deviation=pose?Math.hypot(...s.position.map((x,i)=>x-pose.position[i])):0
   const ok=!!expected&&hash===expected&&!s.errors.length&&deviation<.01&&s.live.filter(x=>x[0]===key).length===1
   console.log(name,lod,ok,errors.length)
   checks.push({id,name,lod,hash,expected,ok,deviation,position:s.position,ms:s.readyAt,calls:s.calls,triangles:s.triangles,MB:net.reduce((s,x)=>s+x,0)/1e6,errors:s.errors})
   fs.writeFileSync(dir+prefix+'-shots.json',JSON.stringify({checks,errors},null,2))
   if(first||id==='3749'||id==='8307'){
    if(pose){
     await p.addStyleTag({content:'.ru-app *:not(iframe):not(:has(iframe)){visibility:hidden!important}iframe{visibility:visible!important}'})
     await p.frames().find(x=>x!==p.mainFrame()).evaluate(()=>{const style=document.createElement('style');style.textContent='body *:not(canvas){visibility:hidden!important}canvas{visibility:visible!important}';document.head.append(style)})
     await p.locator('iframe').screenshot({path:dir+name+'.jpg',quality:88})
    }else await p.screenshot({path:dir+name+'.jpg',quality:88})
   }
  }
 }
 assert(checks.every(x=>x.ok)&&!errors.length)
 } finally {await b.close()}
}
test().catch(e=>{console.error(e);process.exitCode=1})
