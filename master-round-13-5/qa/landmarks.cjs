const fs=require('fs'),assert=require('node:assert/strict'),{launch}=require('../preview-test.cjs')
const {landmarks}=require('../proof/master.json'),{build}=require('./common.cjs')
;(async()=>{
 const browser=await launch(false)
 try{
  const p=await browser.newPage({viewport:{width:390,height:844},isMobile:true,hasTouch:true,deviceScaleFactor:2})
  const rows=[],errors=[]
  p.on('pageerror',e=>errors.push(e.message))
  p.on('response',r=>{if(r.status()>=400)errors.push([r.status(),new URL(r.url()).pathname])})
  await p.goto(fs.readFileSync('phone.url','utf8'))
  await p.waitForFunction(()=>window.app?.getState())
  for(const [key,preview] of Object.entries(landmarks)){
   if(!key.startsWith('building:'))continue
   const buildingId=key.split(':')[1]
   await p.evaluate(buildingId=>app.dispatch({type:'select',patch:{mode:'3d',buildingId,shot:null}}),buildingId)
   await p.waitForFunction(id=>{const s=document.querySelector('iframe')?.contentWindow?.RUN?.snapshot();return s?.selected===id&&!s.busy&&s.readyAt!=null},buildingId)
   const row=await p.evaluate(key=>{
    const s=document.querySelector('iframe').contentWindow.RUN.snapshot()
    return {key,campus:s.campus,mode:s.mode,lod:s.drawn.find(x=>x[0]===key)?.[1],hash:s.liveHashes.find(x=>x[0]===key)?.[1],identity:s.identity,unique:new Set(s.roots).size===s.roots.length,errors:s.errors}
   },key)
   row.pass=row.mode==='orbit'&&row.identity&&row.unique&&!row.errors.length&&(row.lod===1&&row.hash===preview.sha256||row.lod===2&&row.hash===preview.sourceHash)
   rows.push(row)
   console.log(row.key,row.lod,row.pass)
   fs.writeFileSync('proof/'+build+'/landmarks.json',JSON.stringify({build,rows,errors},null,2))
  }
  assert(rows.length===14&&rows.every(r=>r.pass))
  assert.deepEqual(errors,[])
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
