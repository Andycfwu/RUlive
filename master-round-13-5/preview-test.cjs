const fs=require('fs'),{chromium,webkit}=require('../master-round-5/node_modules/playwright-core')
const dir=process.env.HOME+'/Library/Caches/ms-playwright/'
const launch=wk=>wk?webkit.launch({executablePath:dir+'webkit-2359/pw_run.sh'}):chromium.launch({executablePath:dir+'chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell',args:['--use-gl=angle','--use-angle=metal']})
module.exports={launch}
if(require.main===module)(async()=>{
 const wk=process.argv.includes('wk'),b=await launch(wk)
 try{for(const width of (wk?[390]:[390,1440,320])){
 const c=await b.newContext({viewport:{width,height:width===320?568:width===390?844:860},isMobile:width<720,hasTouch:width<720,deviceScaleFactor:width<720?2:1})
 const p=await c.newPage(),errors=[],net=[],tag=(wk?'wk':'d')+width
 p.on('pageerror',e=>errors.push(e.message));p.on('console',m=>{if(['error','warning'].includes(m.type())&&errors.length<10)errors.push(m.text().slice(0,140))})
 p.on('response',r=>r.url().startsWith('http')&&net.push([new URL(r.url()).pathname,+r.headers()['content-length']||0,r.status(),r.headers()['x-rulive-build']]))
 const link=width===1440?'http://127.0.0.1:4335/':fs.readFileSync('phone.url','utf8')
 await p.goto(link);await p.waitForFunction(()=>window.app?.getState);p.setDefaultTimeout(12000)
 const go=patch=>p.evaluate(patch=>app.dispatch({type:'select',patch}),patch)
 let results=[]
 for(const [mode,service,buildingId,shot] of [['map'],['3d'],['walk'],['map','transit','4176'],['walk','explore','4153',1],['walk','explore','3022']]){
 const start=Date.now()
 if(mode!=='map'||service)await go({mode,service,buildingId,shot,...(service==='transit'?{hallId:'livingston',stopId:'livingston-plaza'}:{})})
 if(mode==='map')await p.waitForSelector('canvas[data-campus]',{timeout:6000}).catch(()=>{})
 else if(buildingId!=='3022')await p.waitForFunction(id=>{const s=document.querySelector('iframe')?.contentWindow?.RUN?.snapshot();return s&&!s.busy&&s.selected===id&&s.readyAt!=null},buildingId||'4160').catch(()=>{})
 await p.waitForTimeout(400)
 const r=await p.evaluate(()=>{const s=document.querySelector('iframe')?.contentWindow?.RUN?.snapshot();return {state:app.getState(),text:document.body.innerText.slice(-280),mobile:s?.mobilePayloads,log:s?.log,errors:s?.errors,t:s?.triangles,shot:s?.shot,pad:!!document.querySelector('.ra-pad')?.offsetHeight}})
 const total=net.reduce((a,b)=>a+b[1],0)/1e6;console.log(tag,mode,buildingId,Date.now()-start,total,r.t,r.shot,r.pad,r.errors,errors.slice(-2),r.text.slice(-90))
 await p.screenshot({path:'proof/'+tag+'-'+mode+(buildingId||'')+'.jpg',quality:83})
 results.push({r,total,net:net.splice(0),errors:[...errors]})
 fs.writeFileSync('proof/'+tag+'.json',JSON.stringify(results))
 }
 await c.close()
 }}finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
