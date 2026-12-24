const fs=require('fs'),assert=require('node:assert/strict'),{launch}=require('../preview-test.cjs'),{build}=require('./common.cjs')
const phone=process.argv[2]==='phone',dir='proof/'+build+'/',link=phone?fs.readFileSync('phone.url','utf8'):'http://127.0.0.1:4335/'
;(async()=>{
 const b=await launch(phone),p=await b.newPage(phone?{viewport:{width:390,height:844},isMobile:true,hasTouch:true,deviceScaleFactor:2}:{viewport:{width:1440,height:860}})
 const errors=[],events=[],net=[],way=[]
 p.on('request',r=>{if(new URL(r.url()).pathname.includes('/modules/WAY/'))way.push(r.url())})
 p.setDefaultTimeout(45000)
 p.on('pageerror',e=>errors.push(e.message))
 p.on('console',m=>{if(m.type()==='error')errors.push(m.text().slice(0,180))})
 p.on('response',r=>{if(r.url().startsWith('http'))net.push([r.status(),r.headers()['x-rulive-build'],Number(r.headers()['content-length']||0)])})
 const check=async(tag,id,mode,service='explore')=>{
  await p.waitForFunction(({id,mode,service})=>{
   const a=window.app?.getState?.()
   if(a?.buildingId!==id||a.mode!==mode||a.service!==service)return false
   if(mode==='map')return !!document.querySelector('canvas[data-campus]')
   const s=document.querySelector('iframe')?.contentWindow?.RUN?.snapshot()
   return s&&s.selected===id&&!s.busy&&s.readyAt!=null
  },{id,mode,service})
  await p.waitForTimeout(310)
  const result=await p.evaluate(()=>{
   const s=document.querySelector('iframe')?.contentWindow?.RUN?.snapshot(),c=document.querySelector('canvas[data-campus]')
   let colors
   if(c){let tmp=document.createElement('canvas');tmp.width=60;tmp.height=40;const ctx=tmp.getContext('2d');ctx.drawImage(c,0,0,60,40);colors=new Set(new Uint32Array(ctx.getImageData(0,0,60,40).data.buffer)).size}
   return {state:app.getState(),colors,pose:s?.shot,draw:s?.drawn.find(x=>x[0]==='building:'+s.selected),errors:s?.errors,secure:isSecureContext,reflection:s?.reflection,position:s?.position,stats:s?.timing,triangles:s?.triangles,calls:s?.calls}
  })
  const mb=net.reduce((a,t)=>a+t[2],0)/1e6
  console.log(tag,mb,result.state.stopId,result.colors,result.draw,result.stats?.fps,result.errors)
  assert.deepEqual(net.filter(t=>t[0]>=400||t[0]===200&&t[1]!==build),[])
  assert(mode==='map'?result.colors>12:result.draw?.[1]===(phone?1:2)&&!result.errors.length)
  events.push({tag,mb,...result});net.splice(0)
  await p.screenshot({path:dir+tag+'.jpg',quality:88})
  return result
 }
 try{
 if(phone){
  assert.equal((await p.request.get(new URL('/',link).href)).status(),403)
  await p.goto(link);await check('Safari-map','4160','map')
  await p.locator('.ra-modes button').nth(1).tap()
  await check('Safari-3D','4160','3d')
  const noWalk=async()=>{
   assert.equal(await p.locator('.ra-pad:visible,.rg-angle:visible').count(),0)
   assert.deepEqual(await p.locator('.ra-modes button').allTextContents(),['Map','3D'])
   assert.deepEqual(way,[])
  }
  await noWalk()
  await p.getByRole('button',{name:'Expand 3D view'}).tap()
  await p.locator('.ra-open').tap()
  await p.locator('.ra-modes button').first().tap()
  await check('Safari-map-return','4160','map')
  await p.locator('[data-kind=food][data-id="4176"]').tap()
  await check('Safari-pin','4176','map')
  await p.locator('.ra-place [data-kind=food]').first().tap()
  await check('Safari-dining','4176','map','dining')
  await p.locator('.ra-food button').filter({hasText:/transit|departures/i}).first().tap()
  assert.equal((await check('Safari-plaza','4176','map','transit')).state.stopId,'livingston-plaza')
  await p.getByRole('button',{name:/back to dining/i}).first().tap()
  await check('Safari-return','4176','map','dining')
  await p.locator('.ra-services button').first().tap()
  await p.locator('.ra-place [data-kind=bus]').tap()
  assert.equal((await check('Safari-stop','4176','map','transit')).state.stopId,'livingston-plaza')
  await p.setViewportSize({width:844,height:390})
  await p.goto(new URL('/?building=4176&mode=walk&shot=1',link).href)
  await check('Safari-legacy','4176','3d')
  await noWalk()
  assert(!/mode=walk|shot=1/.test(p.url()))
 }else{
  await p.goto(link+'?building=3834&mode=walk&shot=17')
  await check('Busch-entry','3834','walk')
  await p.evaluate(()=>document.querySelector('iframe').contentWindow.RUN.resetFrames())
  for(const key of ['s','w']){await p.keyboard.down(key);await p.waitForTimeout(4800);await p.keyboard.up(key)
   const s=await check('Busch-'+key,'3834','walk');console.log(s.stats,s.position,s.triangles,s.calls)}
 }
 assert.deepEqual(errors,[])
 }catch(e){console.log(await p.evaluate(()=>app.getState()));throw e}finally{fs.writeFileSync(dir+(phone?'phone':'busch')+'.json',JSON.stringify({build,events,errors},null,2));await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
