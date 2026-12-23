import {touchOnly} from './device.mjs'
import {IDs,titles} from './lookup.mjs'
import {high,known,defaults,centers,labels,token,reduce,readLink,address} from './state.mjs'
import {scene} from './renderer.mjs'
import {views} from './reviewed.mjs'
const shapes={
 Map:'M3 5l6-2 6 2 6-2v16l-6 2-6-2-6 2zM9 3v16M15 5v16',
 '3D':'M12 2L3 7v10l9 5 9-5V7L12 2M3 7l9 5 9-5M12 12v10',
 Walk:'M5 12C2 6 6 0 9 4c2 3-1 5 0 8zM5 15h4v3H6zM16 17c0-4-3-6-1-9 3-4 7 3 5 9zM16 20h3v2h-3z',
 Explore:'M21 12a9 9 0 1 0-18 0 9 9 0 0 0 18 0M16 8l-2.5 5.5L8 16l2.5-5.5z',
 Dining:'M3 3v5q0 3 4 3t4-3V3M7 3v18M19 21V3q-5 4-4 11h4',
 Transit:'M4 17V6q0-3 3-3h10q3 0 3 3v11H4M4 11h16M6 18v3m12-3v3M7 14h1m8 0h1',
 Saved:'M6 21V4q0-1 1-1h10q1 0 1 1v17l-6-4z',
 Campus:'M20 10q0 5-8 12-8-7-8-12a8 8 0 0 1 16 0M15 10a3 3 0 1 0-6 0 3 3 0 0 0 6 0',
 Collapse:'M5 5l14 14M5 19L19 5',Return:'M20 12H4m7-7-7 7 7 7'
}
const savedKey='rulive.bookmarks.v1'
export function mountApp(root,{modules={},initial={},assets={}}={}){
 const ac=new AbortController(),signal=ac.signal
 function on(el,type,handler,opts={}){el.addEventListener(type,handler,{...opts,signal})}
 function el(tag,cls,parent,text){
  const n=document.createElement(tag);n.className=cls;if(text)n.textContent=text;parent.append(n);return n
 }
 function btn(parent,name,fn,cls='',show=true){
  const b=el('button',cls,parent);b.type='button';b.setAttribute('aria-label',name)
  if(shapes[name]){
   const svg=document.createElementNS('http://www.w3.org/2000/svg','svg'),path=document.createElementNS(svg.namespaceURI,'path')
   svg.setAttribute('viewBox','0 0 24 24');svg.setAttribute('aria-hidden','true');path.setAttribute('d',shapes[name]);svg.append(path);b.append(svg)
  }
  if(show)el('span','',b,name)
  b.onclick=fn;return b
 }
 const container=el('div','ru-app',root)
 const css=el('link','',container);css.rel='stylesheet';css.href=new URL('./app.css',import.meta.url)
 const records=new Map(),controllers=new Map(),slots={},q=new URLSearchParams(location.search),review=q.get('review')==='1'
 const urls={catalog:'/search.json',runtime:'/runtime.json',manifest:'/manifest.json',mapBase:'/modules/MAP/map/',...assets}
 let saved=[],memory=false,toastTimer,collapsed=false,queryOnly=q.has('search')||q.has('q')||q.get('view')==='search'
 try{
  const raw=JSON.parse(localStorage.getItem(savedKey)||'[]')
  if(Array.isArray(raw))saved=[...new Set(raw.filter(x=>token(x)&&known(x)))].slice(0,738)
 }catch{memory=true}
 let state=reduce(reduce({...defaults,saved},initial,records),readLink(),records)
 if(queryOnly)state.mode='map'
 const getState=()=>({...state,saved:[...state.saved]})
 const select=patch=>dispatch({type:'select',patch})
 const slot=(name,parent)=>slots[name]=el('div','ra-'+name,parent)
 slot('map',container)
 const stage=el('div','ra-scene',container)
 const header=el('div','ra-head',container)
 const brand=btn(header,'RuLive',()=>select({service:'explore',mode:'map'}),'ra-brand')
 brand.prepend(Object.assign(document.createElement('i'),{textContent:'R'}))
 slot('search',header)
 const nav=el('nav','ra-modes',header);nav.setAttribute('aria-label','View mode')
 const modes=(touchOnly?['Map','3D']:['Map','3D','Walk']).map(x=>btn(nav,x,()=>select({mode:x.toLowerCase()})))
 const campusBox=el('div','ra-campus',header)
 const pin=el('span','ra-pin',campusBox);pin.setAttribute('aria-hidden','true')
 const marker=document.createElementNS('http://www.w3.org/2000/svg','svg'),outline=document.createElementNS(marker.namespaceURI,'path');marker.setAttribute('viewBox','0 0 24 24');outline.setAttribute('d',shapes.Campus);marker.append(outline);pin.append(marker)
 const picker=el('select','',campusBox);picker.setAttribute('aria-label','Campus')
 for(const [key,label] of Object.entries(labels))picker.add(new Option(label,key))
 picker.onchange=()=>select({campus:picker.value,buildingId:centers[picker.value]})
 const bookmark=btn(header,'Saved',()=>showSaved(savedPanel.hidden),'ra-bookmark')
 const savedPanel=el('div','ra-saved',container);savedPanel.hidden=true;savedPanel.setAttribute('aria-label','Saved places');savedPanel.setAttribute('role','region')
 const services=el('nav','ra-services',container);services.setAttribute('aria-label','Campus services')
 const chips=['Explore','Dining','Transit'].map(x=>btn(services,x,()=>select({service:x.toLowerCase()})))
 const demoBadge=el('strong','ra-demo',services,'Demo')
 const card=el('section','ra-card',container)
 const bar=el('div','ra-bar',card)
 const back=btn(bar,'Return',()=>dispatch({type:'back'}),'ra-back')
 const hide=()=>{collapsed=true;layout();reopen.focus()}
 btn(bar,'Collapse',hide,'ra-close',false)
 const collapse=btn(card,'Collapse',hide,'ra-collapse',false)
 for(const k of ['place','food','bus'])slot(k,card)
 slot('way',container)
 const reopen=btn(container,'Show details',()=>{collapsed=false;layout();collapse.focus()},'ra-open')
 const tools=el('div','ra-tools',container)
 const reset=btn(tools,'Reset camera',()=>renderer.reset(getState()),'ra-reset',false);reset.textContent='⌖'
 for(const [id,label,value] of [['plus','Zoom in','+'],['minus','Zoom out','−']])btn(tools,label,()=>renderer.click(id),'',false).textContent=value
 const pad=el('div','ra-pad',container)
 for(const [key,label,mark] of [['W','Forward','↑'],['A','Left','←'],['S','Backward','↓'],['D','Right','→']]){
  const b=btn(pad,label,()=>{},'',false);b.textContent=mark
  b.onpointerdown=e=>{b.setPointerCapture(e.pointerId);renderer.key('keydown','Key'+key)}
  b.onlostpointercapture=()=>renderer.key('keyup','Key'+key)
  b.onkeydown=e=>{if(['Enter',' '].includes(e.key))renderer.key('keydown','Key'+key)}
  b.onkeyup=b.onblur=()=>renderer.key('keyup','Key'+key)
 }
 const credit=el('small','ra-credit',container,'Rutgers GIS · USGS · © OpenStreetMap contributors')
 const status=el('div','ra-notice',container);status.hidden=true;status.setAttribute('role','status')
 const toast=el('div','ra-toast',container);toast.setAttribute('role','status')
 const shots=el('select','ra-shots',container);shots.setAttribute('aria-label','Named viewpoint')
 shots.onchange=()=>{const shot=Number(shots.value);select({shot,mode:high(state.buildingId,shot)?'3d':'walk'})}
 const compare=btn(container,'Compare · B',()=>renderer.click('compare'),'ra-compare')
 const renderer=scene(stage,(msg,failed)=>{
  status.hidden=!msg;status.textContent=msg
  if(failed){btn(status,'Map',()=>select({mode:'map'}));btn(status,'Retry',()=>renderer.retry(state))}
 },review)
 function showSaved(open){
  savedPanel.hidden=!open;bookmark.setAttribute('aria-expanded',String(open))
  if(!open)return
  savedPanel.replaceChildren();el('strong','',savedPanel,'Saved places')
  if(memory)el('p','',savedPanel,'Bookmarks are available for this session only.')
  if(!state.saved.length)el('p','',savedPanel,'Save a building to find it here.')
  for(const id of state.saved){
   const row=el('div','',savedPanel),a=records.get(id)
   btn(row,a?.name||id,()=>select({buildingId:id,campus:a?.campus||state.campus,service:'explore'}))
   btn(row,'Remove '+id,()=>dispatch({type:'save',id}),'',false).textContent='×'
  }
 }
 const ids={search:'REG',place:'REG',map:'MAP',way:'WAY',food:'FOOD',bus:'BUS'}
 function layout(){
  const {mode,service,demo}=state,walk=mode==='walk',map=mode==='map',cinema=walk&&service==='explore'
  Object.assign(container.dataset,{mode,service,compact:String(collapsed),searching:String(queryOnly)})
  modes.forEach(b=>b.setAttribute('aria-pressed',String(b.textContent.toLowerCase()===mode)))
  chips.forEach(b=>b.setAttribute('aria-pressed',String(b.textContent.toLowerCase()===service)))
  picker.value=state.campus;demoBadge.hidden=!demo;slots.map.hidden=!map||queryOnly;stage.hidden=map
  const missing=IDs[state.buildingId]?.[1]===0||walk&&!titles[state.buildingId]?.length
  slots.way.hidden=!cinema||missing;card.hidden=cinema||collapsed||queryOnly;reopen.hidden=cinema||!collapsed||queryOnly
  slots.place.hidden=service!=='explore';slots.food.hidden=service!=='dining';slots.bus.hidden=service!=='transit'
  const returnName=service==='transit'&&(state.hallId||state.buildingId==='4176')?'Back to dining':'Return'
  back.querySelector('span').textContent=returnName;back.setAttribute('aria-label',returnName)
  bar.hidden=service==='explore';collapse.hidden=!bar.hidden;tools.hidden=map||walk||missing;pad.hidden=!cinema||missing;credit.hidden=map
  const list=titles[state.buildingId]||[]
  shots.hidden=touchOnly||map||!list.length||service!=='explore'||(!review&&!!views[state.buildingId])||missing
  if(!shots.hidden){
   if(shots.dataset.id!==state.buildingId){shots.dataset.id=state.buildingId;shots.replaceChildren(...list.map((s,i)=>new Option(s,i)))}
   shots.value=String(walk?(state.shot??(state.buildingId==='3834'?17:['3133','4160','6290','8320','4177'].includes(state.buildingId)?2:1)):(high(state.buildingId,state.shot)?state.shot:0))
  }
  compare.hidden=missing||!review||map||!Object.values(centers).includes(state.buildingId)
 }
 function sync(){
  layout()
  for(const [k,node] of Object.entries(slots)){
   const active=!node.hidden&&(!card.contains(node)||!card.hidden)
   let c=controllers.get(k)
   if(!active){if(c){try{c.destroy()}catch{}controllers.delete(k);node.replaceChildren()}continue}
   try{
    if(!c){
     node.replaceChildren()
     c=modules[ids[k]].mount(node,{slot:k,getState,dispatch,assets:urls,modules,touchOnly,expandScene:hide})
     controllers.set(k,c)
    }
    c.update(getState())
   }catch(e){try{c?.destroy()}catch{}controllers.delete(k);node.textContent='This panel is unavailable.';console.warn(ids[k],e.message)}
  }
  if(state.mode!=='map'&&(IDs[state.buildingId]?.[1]===0||(state.mode==='walk'&&!titles[state.buildingId]?.length))){
   renderer.destroy();status.hidden=false;status.textContent=IDs[state.buildingId]?.[1]===0?'Catalog only. No model is available.':'No exterior view for this destination.';btn(status,'Map',()=>select({mode:'map'}))
  }else renderer.update(state)
 }
 function write(replace=false){
  if(queryOnly)return
  const u=address(state);u.searchParams.delete('search');u.searchParams.delete('q')
  if(!replace&&u.href===location.href)return
  const depth=(history.state?.ruDepth||0)+(replace?0:1)
  history[replace?'replaceState':'pushState']({ruDepth:depth},'',u)
 }
 function dispatch(a){
  if(signal.aborted||!a)return
  if(a.type==='save'&&token(a.id)&&known(a.id)){
   const saved=state.saved.includes(a.id)?state.saved.filter(x=>x!==a.id):[...state.saved,a.id]
   state={...state,saved}
   try{localStorage.setItem(savedKey,JSON.stringify(saved))}catch{memory=true;toast.textContent='Bookmarks are temporary on this device.';clearTimeout(toastTimer);toastTimer=setTimeout(()=>toast.textContent='',3200)}
   sync();showSaved(!savedPanel.hidden);return
  }
  if(a.type==='back'){
   if(state.service==='transit'&&(state.hallId||state.buildingId==='4176'))return select({service:'dining',stopId:null,routeId:null})
   if(history.state?.ruDepth>0){history.back();return}
   return select({service:'explore',mode:'map',stopId:null,routeId:null})
  }
  if(a.type!=='select'||!a.patch||typeof a.patch!=='object')return
  if(a.patch.buildingId!=null&&!known(a.patch.buildingId)&&!Object.hasOwn(titles,a.patch.buildingId))return
  if(queryOnly)queryOnly=false
  const before=state;state=reduce(state,a.patch,records);if(before.service!==state.service||before.buildingId!==state.buildingId||before.mode!==state.mode)card.scrollTop=0;collapsed=false;showSaved(false);write();sync()
 }
 on(window,'popstate',()=>{
  const params=new URLSearchParams(location.search)
  queryOnly=params.has('q')||params.has('search')||params.get('view')==='search'
  state=reduce({...defaults,saved:state.saved},readLink(),records);collapsed=false;showSaved(false);sync()
 })
 on(document,'pointerdown',e=>{if(!savedPanel.contains(e.target)&&!bookmark.contains(e.target))showSaved(false)})
 on(window,'keydown',e=>{
  if(e.defaultPrevented||(!container.contains(e.target)&&e.target!==document.body&&e.target!==window&&e.target!==document))return
  if((e.ctrlKey||e.metaKey)&&e.code==='KeyK'){e.preventDefault();slots.search.querySelector('input')?.focus();return}
  if(e.target.closest?.('input,select,textarea,[contenteditable]'))return
  if(e.code==='Escape'){if(!savedPanel.hidden){showSaved(false);bookmark.focus()}else if(state.mode==='walk')select({mode:'3d'});return}
  if(review&&e.code==='KeyB'&&!e.repeat&&!compare.hidden)compare.click()
  if(state.mode==='walk'&&/^Key[WASD]$/.test(e.code))renderer.key('keydown',e.code)
 })
 on(window,'keyup',e=>{if(/^Key[WASD]$/.test(e.code))renderer.key('keyup',e.code)})
 on(window,'blur',()=>{for(const code of ['KeyW','KeyA','KeyS','KeyD'])renderer.key('keyup',code)})
 showSaved(false);write(true);sync()
 const feed=modules.REG?.acquire?.(urls.catalog)
 signal.addEventListener('abort',()=>feed?.release(),{once:true})
 const catalog=feed?.promise||fetch(urls.catalog,{signal}).then(r=>r.json())
 catalog.then(rows=>{
  if(signal.aborted)return
  for(const row of rows)records.set(row.id,row)
  const c=records.get(state.buildingId)?.campus
  if(c&&c!==state.campus){state={...state,campus:c};write(true);sync()}
  if(records.get(state.buildingId)?.available===false)sync()
  if(!savedPanel.hidden)showSaved(true)
  if(queryOnly){
   const input=slots.search.querySelector('input')
   if(input){input.focus();input.value=q.get('q')||q.get('search')?.replace(/^1$/,'')||'';input.dispatchEvent(new Event('input',{bubbles:true}))}
  }
 }).catch(()=>{})
 return {getState,dispatch,destroy(){clearTimeout(toastTimer);ac.abort();renderer.destroy();for(const c of controllers.values())try{c.destroy()}catch{}controllers.clear();container.remove()}}
}
