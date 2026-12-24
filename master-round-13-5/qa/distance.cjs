const {launch}=require('../preview-test.cjs'),fs=require('fs')
const tag=process.argv[2],baseline=tag==='before',wk=process.argv.includes('webkit')
const dir='proof/'+tag;fs.mkdirSync(dir,{recursive:true})
;(async()=>{
 const b=await launch(wk)
 try{
 for(const w of (wk?[390]:[1440,390])){
 const phone=w===390,host='http://127.0.0.1:4335/',p=await b.newPage({viewport:{width:w,height:phone?844:860},deviceScaleFactor:phone?2:1,isMobile:phone,hasTouch:phone})
 const data=[],errors=[],net=[]
 p.setDefaultTimeout(40000)
 p.on('pageerror',e=>errors.push(e.message))
 p.on('response',r=>{if(!r.url().startsWith('http'))return
 const url=new URL(r.url())
 if(r.status()>=400)errors.push([r.status(),url.pathname])
 net.push([url.pathname.startsWith('/join')?'join':url.pathname,+r.headers()['content-length']||0,r.headers()['x-rulive-build']])})
 const name=(wk?'wk':'d')+w
 if(phone)await p.goto(fs.readFileSync('phone.url','utf8'))
 else await p.goto(host)
 const waitMap=()=>p.waitForFunction(()=>document.querySelector('canvas[data-campus]')&&window.app?.getState)
 await waitMap()
 async function shot(k,id,scene=true){
 if(scene)await p.waitForFunction(id=>{const s=document.querySelector('iframe')?.contentWindow?.RUN?.snapshot();return s&&!s.busy&&s.selected===id&&s.readyAt!=null},id)
 await p.waitForTimeout(230)
 const r=await p.evaluate(()=>{const s=document.querySelector('iframe')?.contentWindow?.RUN?.snapshot();return {state:app.getState(),visible:document.body.innerText.slice(-200),shot:s?.shot,bldg:s?.drawn.filter(x=>x[0].startsWith('building:')),live:s?.live.filter(x=>x[0].startsWith('building:')),first:s?.first,ready:s?.readyAt,delivered:s?.log?.map(x=>[x.id,x.lod,x.bytes]),errors:s?.errors,identity:s?.identity,roots:s?.roots,position:s?.position}})
 await p.screenshot({path:dir+'/'+name+'-'+k+'.jpg',quality:88})
 const mb=net.reduce((n,v)=>n+v[1],0)/1e6
 console.log(name,k,mb.toFixed(2),r.first,r.ready,r.bldg?.filter(x=>x[0]==='building:'+id),r.errors,errors.slice(-1))
 data.push({k,mb,r,errors:[...errors],net:net.splice(0)});fs.writeFileSync(dir+'/'+name+'.json',JSON.stringify(data))
 }
 const go=patch=>p.evaluate(patch=>app.dispatch({type:'select',patch}),patch)
 await shot('map','4160',false)
 await p.locator('.ra-modes button').nth(1).click()
 await shot('student','4160')
 await go({buildingId:'4176',mode:'3d',shot:null})
 await shot('dining','4176')
 for(const [k,from,to] of [['plaza',[83,28,216],[8,1,273]],['far',[145,87,175],[10,2,275]],['near',[48,14,239],[19,4,263]]]){
 await p.evaluate(([a,b])=>document.querySelector('iframe').contentWindow.RUN.camera(a,b),[from,to]);await shot(k,'4176')
 }
 await p.close()
 }
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
