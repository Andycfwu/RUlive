const {routes,m,base}=require('./common.cjs')
module.exports=async({b,session,scene,photo,click,wait,update,state,centers,mapReady,mb})=>{
 const phoneOrbit=(s,id)=>s?.mode==='orbit'&&s.selected===id&&s.hash===base&&s.identity&&!s.errors.length&&s.drawn.some(([key,l])=>key==='building:'+id&&l===1)&&s.liveHashes.some(([key,h])=>key==='building:'+id&&h===require('../proof/master.json').landmarks[key].sha256)
 const active=(s,id)=>!!s&&s.selected===id&&s.hash===base&&!s.study&&!s.errors.length&&s.identity&&new Set(s.roots).size===s.roots.length&&s.drawn.some(a=>a[0]==='building:'+id&&a[1]===2)&&s.liveHashes.some(a=>a[0]==='building:'+id&&a[1]===require('./common.cjs').payload(a[0],s.mobilePayloads?.length?390:1440))
 await session(b,'Links',1440,async o=>{
  const {p,r,open,addRow}=o
  for(const [campus,id] of Object.entries(centers)){
   const q='?campus='+campus+'&building='+id
   await open(q+'&mode=map')
   const paint=await mapReady(p),e=await photo(o,id+'-map')
   addRow(r,campus+' direct Map',paint&&e.app.campus===campus&&e.app.buildingId===id&&r.net.some(a=>a.path.endsWith('/map/'+campus+'.json')&&a.status===200),q+' · '+JSON.stringify(e.app),'MAP','P0',e.file)
   const start=r.net.length
   await open(q+'&mode=walk&shot='+(id==='3834'?17:2))
   const s=await scene(p,id),eye=await photo(o,id+'-walk');eye.scene=s
   addRow(r,campus+' direct Walk',active(s,id)&&s.campus===campus&&eye.app.mode==='walk'&&eye.pixels.sd>=6,q+' · '+mb(r.net.slice(start))+' MB in sequence · shot '+s?.shot+' · sampled '+JSON.stringify(eye.pixels),'APP','P0',eye.file)
  }
 })
 for(const w of [1440])await session(b,'Motion-'+w,w,async o=>{
  const {p,r,open,addRow,cdp}=o,id='4160'
  const link='?campus=livingston&building=4160&mode=walk&shot=2'
  r.loads=[]
  for(const phase of ['cold','warm']){
   const n=r.net.length;await open(link)
   const s=await scene(p,id)
   r.loads.push({phase,s,ms:await p.evaluate(()=>performance.now()),mb:mb(r.net.slice(n)),requests:r.net.length-n})
   addRow(r,phase+' Walk deep link',active(s,id)&&s.shot===2,link+' · '+r.loads.at(-1).mb+' MB')
  }
  const move=async (key,down)=>{
   if(w===1440)return p.keyboard[down?'down':'up'](key)
   const pad=p.locator('.ra-pad button[aria-label="'+(key==='w'?'Forward':'Backward')+'"]')
   const a=await pad.boundingBox()
   if(!a)throw Error('Walk pad invisible')
   await cdp.send('Input.dispatchTouchEvent',{type:down?'touchStart':'touchEnd',touchPoints:down?[{x:a.x+a.width/2,y:a.y+a.height/2}]:[]})
  }
  const frame=()=>p.evaluate(()=>{const {log,...s}=document.querySelector('iframe').contentWindow.RUN.snapshot();return s})
  await p.evaluate(()=>document.querySelector('iframe').contentWindow.RUN.resetFrames())
  r.walk=[await frame()]
  for(const key of ['w','s']){await move(key,true);await p.waitForTimeout(4800);await move(key,false);r.walk.push(await frame())}
  const last=r.walk.at(-1),target=w===1440?60:30
  const distances=r.walk.slice(1).map((v,i)=>Math.hypot(...[0,2].map(k=>v.position[k]-r.walk[i].position[k])))
  const e=await photo(o,'after')
  addRow(r,'Sustained input',distances.every(d=>d>.3)&&active(last,id),(w===1440?'W S':'Touch Forward Backward')+' · 4.8 s each · horizontal metres '+distances.join(', '),'APP','P0',e.file)
  addRow(r,'Sustained FPS',last.timing.fps>=target,JSON.stringify(last.timing)+' vs '+target+' FPS. Includes direction reversal.','APP','P1',e.file)
 })
 await session(b,'Protected',1440,async o=>{
  const {p,r,open,addRow}=o
  await open('?mode=walk&building=4160&shot=2&study=1')
  r.roots=[]
  for(const id of ['4160',...Object.keys(m.protected).filter(x=>x!=='4160')]){
   if(id!=='4160')await update(p,{buildingId:id,mode:'walk',shot:1})
   const s=await scene(p,id)
   const e=await photo(o,id)
   r.roots.push({id,s})
   addRow(r,id+' protected Walk',active(s,id)&&e.pixels.sd>6,'APP select '+id+' · active LOD 2 and digest, sampled '+JSON.stringify(e.pixels)+' · '+s?.roots?.length+' unique check. Review the captured frame.','APP','P0',e.file)
  }
 })
 await session(b,'Lifecycle',390,async o=>{
  const {p,r,open,addRow,cdp}=o
  await open('')
  const heap=async()=>{await cdp.send('HeapProfiler.collectGarbage');return (await cdp.send('Runtime.getHeapUsage')).usedSize}
  r.cycles=[]
  for(let i=0;i<4;i++){
   if(i){await p.evaluate(()=>QA.mount());await update(p,{mode:'map'})}
   await mapReady(p)
   for(const [campus,buildingId] of Object.entries(centers)){
    await update(p,{campus,buildingId,mode:'3d'});await p.waitForTimeout(80)
   }
   await update(p,{campus:'livingston',buildingId:'4160',mode:'walk',shot:2})
   const s=await scene(p,'4160'),a=await state(p)
   await p.evaluate(()=>QA.destroy());await wait(p)
   const remains=await p.locator('#app > *, canvas, iframe').count()
   r.cycles.push({s,a,remains,heap:await heap()})
   addRow(r,'Cycle '+(i+1),phoneOrbit(s,'4160')&&a.mode==='3d'&&a.buildingId==='4160'&&!remains,'5 rapid selections → 4160 Walk link to 3D → destroy. Residual nodes '+remains+' · heap '+r.cycles.at(-1).heap,'APP','P0')
  }
  const h=r.cycles.map(v=>v.heap),delta=(h.at(-1)-h[0])/1e6
  addRow(r,'Post-GC heap trend',delta>10?false:null,h.join(' → ')+' bytes, Δ '+delta.toFixed(2)+' MB. QA alert above +10 MB. Four cycles cannot establish steady-state memory.')
 })
 await session(b,'Offline',390,async o=>{
  const {p,r,open,addRow}=o
  await open('?campus=college-avenue&building=3022&mode=walk')
  const h=await photo(o,'held')
  addRow(r,'Held place',h.app.buildingId==='3022'&&/catalog only|no model|unavailable/i.test(h.text)&&!r.net.some(v=>v.path.endsWith('.glb')),JSON.stringify(h.app),'APP','P0',h.file)
  addRow(r,'Held controls',!(await p.locator('.ra-pad button').first().isVisible()),'Check whether movement buttons remain visible behind the catalog-only message.','APP','P1',h.file)
  await open('?building=not-real&service=unknown&mode=oops&shot=-1')
  const s=await state(p)
  addRow(r,'Malformed link',s.buildingId==='4160'&&s.service==='explore'&&s.mode==='map'&&s.shot==null,JSON.stringify(s))
  for(const service of ['dining','transit']){
   const q='?campus=livingston&building=4176&hall=livingston&service='+service+(service==='transit'?'&stop=livingston-plaza':'')
   const owner=service==='dining'?'FOOD':'BUS'
   await open(q+'&demo=1');await wait(p)
   const d=await photo(o,service+'-demo')
   addRow(r,service+' explicit demo',d.app.demo&&/demo/i.test(d.text),q+'&demo=1',''+owner,'P0',d.file)
   await update(p,{demo:false});await wait(p)
   const a=await photo(o,service+'-default')
   const hidden=await p.evaluate(()=>Array.from(document.querySelectorAll('#app *:not(script,style)')).flatMap(n=>Array.from(n.childNodes).filter(c=>c.nodeType===3).map(c=>c.textContent)).join(' '))
   const suspect=hidden.match(/\b(?:\d{1,2}:\d{2}\s*[ap]m|\d+\s*min(?:utes)?|roasted tomato pasta|sesame rice bowl|grilled chicken|black bean bowl|synthetic times|\d+\s*kcal)\b/ig)
   addRow(r,service+' demo cleared',!a.app.demo&&!suspect&&/offline|unavailable|not connected/i.test(a.text),'Toggle demo off · DOM including hidden text '+JSON.stringify(suspect),owner,'P0',a.file)
  }
 })
 for(const [name,key,owner] of [['catalog','/search.json','REG'],['map','/modules/MAP/map/livingston.json','MAP'],['viewer','/view.js','APP']]){
  const route=routes.get(key)
  try{
   routes.delete(key)
   await session(b,'Injected-'+name,390,async o=>{
    const {p,r,open,addRow}=o
    await open(name==='viewer'?'?mode=walk&building=4160':'')
    await p.waitForTimeout(name==='viewer'?3000:900)
    const e=await photo(o,'missing'),injected=r.net.some(n=>n.path===key&&n.status===404)
    addRow(r,'Injected failure fallback',injected?({map:/campus map unavailable|map could not/i,catalog:/places unavailable|retry search/i,viewer:/3D unavailable|scene timed out|scene unavailable/i})[name].test(e.text):null,'QA 404 '+key+' detected '+injected+' · '+e.text.slice(-210),owner,'P1',e.file)
    if(injected&&route){
     routes.set(key,route)
     const retry=p.getByRole('button',{name:/retry|try again/i})
     if(await retry.count()){
      await click(p,retry,true)
      const restored=name==='viewer'?phoneOrbit(await scene(p,'4160'),'4160'):name==='map'?await mapReady(p):await p.getByText('84 Joyce Kilmer Avenue',{exact:true}).first().waitFor({state:'visible',timeout:3500}).then(()=>true,()=>false)
      const shot=await photo(o,'retry')
      addRow(r,'Retry after restoration',restored,'Restore same allowlist entry, tap retry, verify visible recovery.',owner,'P1',shot.file)
     }else addRow(r,'Retry after restoration',null,'Retry control absent',owner)
    }
   },{degraded:true})
  }finally{if(route)routes.set(key,route)}
 }
}
