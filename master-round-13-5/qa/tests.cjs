const {routes,base,m,fs,url,write}=require('./common.cjs')
const centers={livingston:'4160',busch:'3834','college-avenue':'3133',cook:'6290',douglass:'8320'}
const mb=net=>+(net.reduce((n,q)=>n+(q.wire||0),0)/1e6).toFixed(4)
const state=p=>p.evaluate(()=>QA.api.getState())
const update=(p,patch)=>p.evaluate(patch=>QA.api.dispatch({type:'select',patch}),patch)
const wait=p=>p.waitForTimeout(220)
const render=()=>{const w=document.querySelector('iframe')?.contentWindow;if(!w?.RUN)return null;const {log,...s}=w.RUN.snapshot();return s}
async function scene(p,id){
 await p.waitForFunction(id=>{const w=document.querySelector('iframe')?.contentWindow;if(!w?.RUN)return document.querySelector('.ra-notice')?.innerText.includes('unavailable');const s=w.RUN.snapshot();return s.selected===id&&!s.busy&&s.readyAt!=null},id,{timeout:14000}).catch(()=>{})
 await wait(p);return p.evaluate(render)
}
function painted(){
 const c=document.querySelector('.ra-map canvas,canvas[role=application]')
 if(!c?.width||!c.clientWidth||!c.clientHeight)return false
 const qc=document.createElement('canvas');qc.width=64;qc.height=48;const t=qc.getContext('2d');t.drawImage(c,0,0,64,48)
 return new Set(new Uint32Array(t.getImageData(0,0,64,48).data.buffer)).size>12
}
async function mapReady(p){await p.waitForFunction(painted,null,{timeout:3600}).catch(()=>{});return p.evaluate(painted)}
const pixels=async(p,jpg)=>p.evaluate(async b=>{
 const im=new Image();im.src='data:image/jpeg;base64,'+b;await im.decode()
 const c=document.createElement('canvas');c.width=96;c.height=54
 const g=c.getContext('2d')
 g.drawImage(im,im.width*(innerWidth>700?.37:.04),im.height*.21,im.width*(innerWidth>700?.52:.9),im.height*.28,0,0,96,54)
 const a=g.getImageData(0,0,96,54).data,colors=new Set(),l=[]
 for(let i=0;i<a.length;i+=4){colors.add((a[i]>>4)*256+(a[i+1]>>4)*16+(a[i+2]>>4));l.push((a[i]+a[i+1]+a[i+2])/3)}
 const avg=l.reduce((s,v)=>s+v,0)/l.length
 return {colors:colors.size,sd:Math.round(Math.sqrt(l.reduce((s,x)=>s+(x-avg)**2,0)/l.length))}
},jpg.toString('base64'))
async function photo(o,label,ref){
 const {p,r,path}=o
 await wait(p)
 const file=r.name+'-'+label+'.jpg',buf=await p.screenshot({path:path+'/'+file,quality:85})
 const v=await p.evaluate(()=>{
  const app=QA.api?.getState(),box=e=>{let {x,y,width:w,height:h}=e.getBoundingClientRect();return [x,y,w,h].map(Math.round)}
  const nav=[...document.querySelectorAll('nav button')].filter(e=>e.getBoundingClientRect().width).map(e=>{const [x,y,w,h]=box(e);return {name:e.textContent,rect:[x,y,w,h],hit:e.contains(document.elementFromPoint(x+w/2,y+h/2))}})
  const el=document.querySelector('.ra-search input'),active=document.activeElement
  return {app,url:location.href,text:document.body.innerText.slice(0,2200),nav,search:el&&box(el),overflow:document.documentElement.scrollWidth-innerWidth,focus:active?.getAttribute('aria-label')||active?.tagName,unnamed:[...document.querySelectorAll('button')].filter(e=>e.offsetWidth&&!e.textContent.trim()&&!e.getAttribute('aria-label')&&!e.title).length}
 })
 const e={label,file,ref,...v,pixels:await pixels(p,buf)}
 r.events.push(e);return e
}
const click=async(p,loc,mobile)=>{await loc.first().waitFor({state:'visible',timeout:2400});await loc.first()[mobile?'tap':'click']({timeout:2400})}
function flags(r,e,addRow){
 const a=e.app,active=e.nav.filter(v=>v.hit),good=e.nav.length>=(r.w<700?5:6)&&active.length===e.nav.length
 const data=JSON.stringify(e.nav.filter(v=>!v.hit))
 addRow(r,e.label+' controls',good&&e.overflow<2&&e.unnamed===0,'nav '+active.length+'/'+e.nav.length+', clipped '+data+' · unnamed buttons '+e.unnamed+' · horizontal overflow '+e.overflow+'px','APP','P1',e.file)
 addRow(r,e.label+' default content',!a.demo&&!/\b(?:grilled chicken|black bean bowl|12:14 PM|12:19 PM|plan a trip|32 g protein)\b/i.test(e.text),'Demo off. Check visible text for example meals, times and trip actions.',a.service==='transit'?'BUS':a.service==='dining'?'FOOD':'APP','P0',e.file)
}
async function combinations(o){
 const {p,r,open,addRow}=o,mobile=r.w<700
 await open('');const map=await mapReady(p)
 const ms=await p.evaluate(()=>performance.now());await wait(p)
 const cold=mb(r.net),bytes=mobile?2:3
 r.initial={map,ms,cold,requests:r.net.length}
 addRow(r,'Map startup',map&&ms<=(mobile?3000:2000)&&cold<=bytes,ms.toFixed(1)+' ms from navigation through sampled paint · '+cold+' MB / '+bytes+' MB · canvas variation '+map,'MAP')
 addRow(r,'Lazy renderer',!r.net.some(a=>/\.glb$|\/view\.js$|scene\.mjs$|viewer\.html$/.test(a.path)),'Open default link. Check request sequence before first mode change.','APP','P0')
 const s0=await state(p)
 addRow(r,'Default destination',s0.buildingId==='4160'&&s0.service==='explore'&&s0.mode==='map'&&!s0.demo,JSON.stringify(s0))
 let index=r.net.length
 await p.reload();await p.waitForFunction(()=>window.QA?.api);await mapReady(p);await wait(p)
 r.warm={mb:mb(r.net.slice(index)),ms:await p.evaluate(()=>performance.now())}
 const services=['explore','dining','transit'],modes=mobile?['map','3d']:['map','3d','walk']
 for(const mode of modes){
  index=r.net.length
  if(mode!=='map'){
   await update(p,{buildingId:'4160',service:'explore',shot:null})
   await click(p,p.getByRole('navigation',{name:'View mode'}).getByRole('button',{name:mode==='3d'?'3D':'Walk',exact:true}),mobile)
  }
  for(const service of services){
   if(service!=='explore')await click(p,p.getByRole('navigation',{name:'Campus services'}).getByRole('button',{name:new RegExp('^'+service+'$','i')}),mobile)
   await wait(p)
   const st=await state(p)
   const snap=mode==='map'?null:await scene(p,st.buildingId)
   const label=service+'-'+mode,ref=service==='explore'?'study-'+r.w+'-'+modes.indexOf(mode)+'.jpg':'services-'+r.w+'-'+services.indexOf(service)+'.jpg'
   const e=await photo(o,label,ref);e.scene=snap;flags(r,e,addRow)
   const panel=await p.evaluate(service=>document.querySelector({explore:'.ra-place',dining:'.ra-food',transit:'.ra-bus'}[service])?.innerText,service)
   const valid=e.app.mode===mode&&e.app.service===service&&e.app.buildingId==='4160'&&!!(mode==='walk'&&service==='explore'?e.text:panel)&&!/(panel is unavailable|fixture)/i.test(panel||'')
   addRow(r,label+' state and panel',valid,JSON.stringify(e.app)+' · '+(panel||'').slice(0,115),'APP','P0',e.file)
   let ok
   if(mode==='map')ok=await p.evaluate(painted)
   else{
    const id='building:'+st.buildingId,asset=m.assets.find(v=>v.id===id&&v.lod===2)
    ok=!!snap&&snap.hash===base&&snap.mode===(mode==='walk'?'eye':'orbit')&&!snap.study&&!snap.errors.length&&snap.identity&&new Set(snap.roots).size===snap.roots.length&&snap.drawn.some(t=>t[0]===id)&&snap.liveHashes.some(t=>t[0]===id&&(mode==='3d'||require('./common.cjs').payload(id,r.w)===t[1]))
    if(mode==='walk'&&service==='explore')addRow(r,'Joyce Kilmer',snap?.shot===2&&/Joyce Kilmer/i.test(e.text),'4160 · expected shot 2, observed '+snap?.shot,'WAY','P0',e.file)
   }
   addRow(r,label+' render',ok&&e.pixels.colors>=8&&e.pixels.sd>=6,'Sampled central picture '+JSON.stringify(e.pixels)+' · inspect screenshot for actual occlusion.',mode==='map'?'MAP':'APP','P0',e.file)
   if(mode==='3d'&&service==='explore'){
    const transfer=mb(r.net.slice(index));r.lazy=transfer
    addRow(r,'First neighborhood',transfer<=(mobile?8:15),'Map → 3D '+transfer+' MB including lazy code. Budget '+(mobile?8:15)+' MB.','APP','P1',e.file)
   }
  }
 }
 const start=await p.evaluate(()=>performance.now())
 await update(p,{mode:'map',service:'explore'});await wait(p)
 addRow(r,'Renderer unmounted',!(await p.locator('iframe').count()),'Return to Map. Elapsed '+Math.round(await p.evaluate(()=>performance.now())-start)+'ms')
}
async function journey(o){
 const {p,r,open,addRow}=o,mobile=r.w<700
 await open('?search=1');await wait(p)
 const input=p.locator('.ra-search input').first()
 await input.waitFor({state:'visible'})
 if(!mobile){await p.keyboard.press('Control+k');addRow(r,'Keyboard focus',await input.evaluate(e=>e===document.activeElement),'Control+K → search')}
 const search=async(q,id)=>{
  const t=await p.evaluate(()=>performance.now());await input.fill(q)
  const option=p.getByRole('option').filter({hasText:new RegExp('\\b'+id+'\\b')}).first()
  await option.waitFor({state:'visible',timeout:3000});await p.evaluate(()=>new Promise(f=>requestAnimationFrame(()=>requestAnimationFrame(()=>f()))))
  const ms=await p.evaluate(()=>performance.now())-t
  addRow(r,'Cached visible '+q,ms<=100,ms.toFixed(1)+' ms from fill start through two animation frames including Playwright overhead','REG');if(mobile)await option.tap();else{await input.press('ArrowDown');await input.press('Enter')}
  await wait(p);const s=await state(p)
  addRow(r,'Search '+q,s.buildingId===id,'Selected '+s.buildingId+' · element visible '+ms.toFixed(1)+' ms from fill start','REG')
 }
 await input.fill('no-such-ru-qa-456');await wait(p)
 addRow(r,'Empty search',/no match|no result/i.test(await p.locator('body').innerText()),'Type a nonexistent campus name.','REG')
 addRow(r,'Search isolation',!r.net.some(t=>/\.glb$|\/view\.js$|\/map\/.*\.json$|viewer\.html$/.test(t.path)),'?search=1 before choosing a result.','APP','P0')
 r.searchMB=mb(r.net);await search('LSC','4160')
 await click(p,p.getByRole('button',{name:/^save place$|^save livingston student/i}),mobile)
 await p.reload();await p.waitForFunction(()=>window.QA?.api);await wait(p)
 addRow(r,'Bookmark reload',(await state(p)).saved.includes('4160'),'Save place, reload, inspect saved IDs')
 await click(p,p.getByRole('navigation',{name:'View mode'}).getByText(mobile?'3D':'Walk',{exact:true}),mobile)
 const shot=await scene(p,'4160')
 if(mobile)addRow(r,'Phone orbit',shot?.mode==='orbit'&&shot.drawn.some(t=>t[0]==='building:4160')&&!(await p.locator('.ra-pad:visible,.rg-angle:visible').count())&&!(await p.getByRole('button',{name:'Walk',exact:true}).count()),'Phone Map to 3D','APP','P0')
 else addRow(r,'Entrance',shot?.shot===2&&!shot.study,'LSC to Walk · runtime shot '+shot?.shot,'WAY','P0')
 await search('4176','4176')
 const dining=p.locator('.ra-place button').filter({hasText:/dining/i})
 await click(p,dining,mobile)
 const d=await photo(o,'Dining','services-'+r.w+'-1.jpg')
 addRow(r,'Dining context',d.app.buildingId==='4176'&&!!d.app.hallId&&d.app.service==='dining'&&/offline|unavailable|not connected|unconfirmed/i.test(d.text),JSON.stringify(d.app),'FOOD','P0',d.file)
 await click(p,p.locator('.ra-food button').filter({hasText:/transit|departures/i}),mobile)
 const t=await photo(o,'Plaza','services-'+r.w+'-2.jpg')
 const returnBox=await p.getByRole('button',{name:/back to dining/i}).last().evaluate(e=>{
  const r=e.getBoundingClientRect()
  return {h:r.height,top:e.contains(document.elementFromPoint(r.x+r.width/2,r.y+3)),bottom:e.contains(document.elementFromPoint(r.x+r.width/2,r.bottom-3))}
 }).catch(()=>null)
 addRow(r,'Return action fully exposed',returnBox?.top&&returnBox?.bottom,'Before automatic scroll, hit test top and bottom of Back to dining · '+JSON.stringify(returnBox),'BUS + APP','P1',t.file)
 const expected=await p.evaluate(()=>QA.modules.BUS.stops.find(s=>/Livingston Plaza/i.test(s.name))?.id)
 const holds=s=>s.buildingId==='4176'&&s.hallId===d.app.hallId&&!!s.hallId
 addRow(r,'Nearby departures',holds(t.app)&&t.app.stopId===expected&&!!expected&&t.app.service==='transit'&&/unavailable|offline|not connected/i.test(t.text),JSON.stringify(t.app),'FOOD + BUS','P0',t.file)
 await click(p,p.getByRole('button',{name:/back to dining|^return$/i}).last(),mobile);await wait(p)
 const back=await state(p);addRow(r,'Back to Dining',holds(back)&&back.service==='dining'&&back.stopId==null,JSON.stringify(back),'APP','P0')
 const depth=await p.evaluate(()=>history.length)
 await p.goBack();await wait(p);const prev=await state(p)
 await p.goForward();await wait(p);const fwd=await state(p)
 addRow(r,'Browser history',holds(prev)&&prev.service==='transit'&&holds(fwd)&&fwd.service==='dining'&&await p.evaluate(()=>history.length)===depth,JSON.stringify({prev,fwd,depth}),'APP','P0')
 await update(p,{buildingId:'4147',service:'explore'});const reset=await state(p)
 addRow(r,'Stale service state',['hallId','stopId','routeId','shot'].every(k=>reset[k]==null),JSON.stringify(reset))
}
module.exports=async({b,session,names,result,check,save,path})=>{
 const missing=['MAP','WAY','BUS','FOOD','REG'].filter(k=>!names.includes(k))
 if(missing.length){check('Combined','Nine combinations',null,'Missing '+missing.join(', '),'APP','P0');return}
 if(process.argv[2]==='targeted'){
  for(const w of [320,390,1440])await session(b,'Journey-'+w,w,journey)
  await session(b,'Targeted',1440,async o=>{
   const {p,open,r,addRow}=o
   await open('?campus=livingston&building=4153&mode=walk&shot=1')
   const s=await scene(p,'4153'),view=await photo(o,'shot1')
   const shots=await p.evaluate(async()=>QA.modules.WAY.viewpoints(await (await fetch(QA.assets.runtime)).json(),'4153').map(v=>v.shot))
   addRow(r,'4153 caption',s?.shot===view.app.shot&&shots.includes(s.shot)&&!/View unavailable/i.test(view.text),'4153 direct shot 1 · active '+s?.shot+' · WAY offers '+shots,'APP + WAY','P1',view.file)
   for(const [campus,buildingId] of Object.entries(centers)){
    await update(p,{campus,buildingId,mode:'map',service:'explore'})
    const paintedNow=await mapReady(p);await wait(p)
    const e=await photo(o,campus)
    addRow(r,campus+' map after switch',paintedNow&&e.app.campus===campus&&e.app.buildingId===buildingId&&r.net.some(t=>t.path.endsWith('/map/'+campus+'.json')&&t.status===200),JSON.stringify(e.app),'MAP','P1',e.file)
   }
  })
  return
 }
 for(const w of [1440,390,320])await session(b,'Modes-'+w,w,combinations)
 for(const w of [1440,390,320])await session(b,'Journey-'+w,w,journey)
 await require('./stress.cjs')({b,session,scene,photo,click,wait,update,state,centers,mapReady,mb})
}
