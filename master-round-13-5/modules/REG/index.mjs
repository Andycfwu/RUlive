import {search,catalog,area,norm} from './rank.mjs'
export {search}
const feeds=new Map(),retrySets=new Map()
export function acquire(path){
 const u=new URL(path,location.href)
 if(u.origin!==location.origin)throw Error('Local catalog required')
 let feed=feeds.get(u.href)
 if(!feed){
  const abort=new AbortController()
  feed={abort,n:0,promise:fetch(u,{signal:abort.signal}).then(r=>{
   if(!r.ok)throw Error('Unavailable')
   return r.json()
  }).then(rows=>{if(!Array.isArray(rows))throw Error('Invalid catalog');catalog(rows);return rows})}
  feeds.set(u.href,feed)
  feed.promise.catch(()=>{if(feeds.get(u.href)===feed)feeds.delete(u.href)})
 }
 feed.n++
 return {promise:feed.promise,release(){if(!--feed.n){feed.abort.abort();if(feeds.get(u.href)===feed)feeds.delete(u.href)}}}
}
const paths={search:'M19 19l-4-4M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0',save:'M6 3h12v18l-6-4-6 4z',close:'M6 6l12 12M6 18L18 6',arrow:'M9 6l6 6-6 6',cube:'M12 2l9 5v10l-9 5-9-5V7z M3 7l9 5 9-5M12 12v10',map:'M3 5l6-2 6 2 6-2v16l-6 2-6-2-6 2zM9 3v16m6-14v16',walk:'M5 12C3 4 9 1 10 7v5zM5 15h5v2H6z M14 15v-5c2-7 8-1 5 5zM14 18h5l-1 2h-4z',food:'M5 3v6c0 4 6 4 6 0V3M8 3v18M18 21V3q-5 2-4 11h4',bus:'M5 18V6q0-3 3-3h8q3 0 3 3v12H5zM5 7h14M5 13h14M7 19v2m10-2v2M8 15.5h1m6 0h1',place:'M5 21V4h10v17M3 21h18m-6-10h4v10M8 8h1m2 0h1m-4 4h1m2 0h1m-4 4h1m2 0h1',book:'M3 4q6-1 9 2 3-3 9-2v15q-6-1-9 2-3-3-9-2zM12 6v15'}
function icon(id){
 const svg=document.createElementNS('http://www.w3.org/2000/svg','svg'),p=document.createElementNS(svg.namespaceURI,'path')
 for(const [k,v] of Object.entries({viewBox:'0 0 24 24',fill:'none',stroke:'currentColor','stroke-linejoin':'round','stroke-linecap':'round','stroke-width':'1.8','aria-hidden':'true'}))svg.setAttribute(k,v)
 p.setAttribute('d',paths[id]);svg.append(p);return svg
}
function el(tag,cls,...items){const e=document.createElement(tag);if(cls)e.className='rg-'+cls;e.append(...items);return e}
function button(cls,label,fn,...parts){const b=el('button',cls,...parts);b.type='button';b.setAttribute('aria-label',label);b.onclick=fn;return b}
const mark=(r)=>/library/i.test(r.name)?'book':/dining/i.test(r.name)?'food':'place'
const hint=r=>[area(r),r.id,!r.available?'Catalog only':''].filter(Boolean).join(' · ')
function jump(ctx,r){
 const s=ctx.getState(),patch={buildingId:r.id,service:'explore',shot:null,stopId:null,routeId:null,hallId:null,mode:!r.available||s.mode==='walk'?'map':s.mode}
 if(r.campus)patch.campus=r.campus
 ctx.dispatch({type:'select',patch})
}
let sequence=0
function finder(node,ctx,retry){
 const input=el('input'),list=el('div','list'),status=el('div','status'),pop=el('div','pop',status,list)
 const id='ru-reg-'+(++sequence)
 let state=ctx.getState(),rows=null,error=false,open=false,active=-1,matches=[],shown=0,savedOnly=false
 const clear=button('clear','Clear search',()=>{input.value='';savedOnly=false;input.focus();show()},icon('close'))
 const key=el('kbd','key','⌘ K');key.setAttribute('aria-hidden','true')
 input.type='search';input.placeholder='Search Rutgers';input.autocomplete='off';input.spellcheck=false;input.enterKeyHint='search'
 for(const [k,v] of Object.entries({role:'combobox','aria-label':'Search Rutgers','aria-controls':id,'aria-expanded':'false','aria-autocomplete':'list'}))input.setAttribute(k,v)
 list.id=id;list.setAttribute('role','listbox');list.setAttribute('aria-label','Places');status.setAttribute('role','status')
 node.append(el('div','bar',icon('search'),input,clear,key),pop)
 clear.hidden=pop.hidden=true
 const saved=r=>state.saved?.includes(r.id)
 function hide(){
  open=false;active=-1;pop.hidden=true;input.setAttribute('aria-expanded','false');input.removeAttribute('aria-activedescendant');key.hidden=!!input.value;clear.hidden=!input.value
 }
 function choose(r){input.value='';savedOnly=false;hide();input.blur();jump(ctx,r)}
 function more(){
  const end=Math.min(shown+24,matches.length)
  for(;shown<end;shown++){
   const r=matches[shown],i=shown
   const detail=[hint(r),r.address].filter(Boolean).join(' · ')
   const opt=el('div','option',el('span','symbol',icon(saved(r)?'save':mark(r))),el('span','text',el('strong','',r.name),el('small','',detail)))
   if(saved(r))opt.setAttribute('aria-label',r.name+', saved, '+detail)
   opt.id=id+'-'+i;opt.setAttribute('role','option');opt.setAttribute('aria-selected','false');opt.setAttribute('aria-posinset',i+1);opt.setAttribute('aria-setsize',matches.length)
   opt.onmousedown=e=>e.preventDefault();opt.onclick=()=>choose(r);list.append(opt)
  }
 }
 list.onscroll=()=>{if(list.scrollTop+list.clientHeight>=list.scrollHeight-80)more()}
 function highlight(i){
  if(!matches.length)return
  if(active>=0)list.children[active]?.setAttribute('aria-selected','false')
  active=(i+matches.length)%matches.length
  while(shown<=active)more()
  const opt=list.children[active];opt.setAttribute('aria-selected','true');input.setAttribute('aria-activedescendant',opt.id)
  opt.scrollIntoView({block:'nearest'})
 }
 function show(){
  open=true;pop.hidden=false;input.setAttribute('aria-expanded','true');input.removeAttribute('aria-activedescendant')
  const q=input.value.trim();clear.hidden=!input.value;key.hidden=true
  list.replaceChildren();list.scrollTop=0;status.replaceChildren();active=-1;shown=0;matches=[]
  if(error){const tryAgain=button('retry','Retry search',()=>{retry();input.focus()},'Try again');tryAgain.onmousedown=e=>e.preventDefault();status.append('Places unavailable. ',tryAgain);return}
  if(!rows){status.textContent='Loading places…';return}
  const bookmarks=(state.saved||[]).map(i=>catalog(rows).ids.get(i)).filter(Boolean)
  matches=q?search(rows,q,state.campus):savedOnly||bookmarks.length?bookmarks:rows.filter(r=>['4160','3133','3834','6290','8320'].includes(r.id)).sort((a,b)=>Number(b.campus===state.campus)-Number(a.campus===state.campus))
  status.textContent=!rows.length?'No places in this catalog':q?matches.length?matches.length+' place'+(matches.length===1?'':'s'):'No matches. Try a name, address or ID.':bookmarks.length?'Saved places':savedOnly?'No saved places yet':'Student centers'
  more()
 }
 input.onfocus=show;input.onclick=()=>{if(!open)show()};input.oninput=()=>{savedOnly=false;show()}
 input.onkeydown=e=>{
  if(e.isComposing)return
  if(e.key==='Escape'){hide();input.blur()}
  else if(e.key==='ArrowDown'||e.key==='ArrowUp'){if(!open)show();highlight(e.key==='ArrowDown'?active+1:active<0?-1:active-1)}
  else if(e.key==='Enter'&&open){if(error)retry();else if(matches.length)choose(matches[Math.max(0,active)])}
  else return
  e.stopPropagation();e.preventDefault()
 }
 node.onfocusout=e=>{if(!node.contains(e.relatedTarget))hide()}
 return {update(s,r,failed){const changed=s.buildingId!==state.buildingId||s.service!==state.service;state=s;rows=r;error=failed;if(changed)hide();else if(open)show()},focus(){input.focus();show()},showSaved(){input.value='';savedOnly=true;input.focus();show()}}
}
const previews=new Set(['3133','3834','4145','4146','4147','4153','4160','4176','4177','4178','4179','4181','6290','8320'])
function distance(a,b){
 if(![a.lon,a.lat,b.lon,b.lat].every(Number.isFinite))return Infinity
 const rad=Math.PI/180
 const h=Math.sin((b.lat-a.lat)*rad/2)**2+Math.cos(a.lat*rad)*Math.cos(b.lat*rad)*Math.sin((a.lon-b.lon)*rad/2)**2
 return 12742000*Math.asin(Math.min(1,Math.sqrt(h)))
}
function near(r,items){
 return items.map(x=>({x,d:distance(r,x)})).filter(v=>Number.isFinite(v.d)).sort((a,b)=>a.d-b.d||a.x.id.localeCompare(b.x.id))
}
const meters=d=>d<10?'<10 m':d>=1000?(d/1000).toFixed(1)+' km':Math.round(d/10)*10+' m'
function place(node,ctx,retry){
 let runtime=null,controller,pending=false,pointError=false,last=''
 function views(){
  if(pending||runtime||pointError||!ctx.assets.runtime||!ctx.modules?.WAY?.viewpoints)return
  pending=true;controller=new AbortController()
  const url=new URL(ctx.assets.runtime,location.href)
  if(url.origin!==location.origin)return
  fetch(url,{signal:controller.signal}).then(r=>{if(!r.ok)throw Error();return r.json()}).then(data=>{runtime=data},()=>{pointError=true}).finally(()=>{
   if(!controller.signal.aborted){pending=false;last='';if(node.isConnected)update(ctx.getState(),current,false)}
  })
 }
 let current
 function update(s,rows,error){
  current=rows
  const key=[s.buildingId,s.mode,s.saved?.includes(s.buildingId),s.shot,rows?.length,error].join('|')
  if(last===key)return
  const keep=node.querySelector('.rg-save')===document.activeElement,expanded=node.querySelector('details')?.open&&node.dataset.id===s.buildingId
  last=key;node.dataset.id=s.buildingId
  node.replaceChildren()
  if(error){node.append(el('div','note','Places unavailable. ',button('retry','Retry loading places',retry,'Try again')));return}
  if(!rows){node.append(el('div','note','Loading place…'));return}
  const row=catalog(rows).ids.get(s.buildingId)
  if(!row){node.append(el('div','note',rows.length?'Search for a place to explore.':'No places in this catalog.'));return}
  if(!ctx.touchOnly&&s.mode==='3d'&&row.available&&previews.has(row.id))views()
  let points=[]
  if(runtime)try{points=ctx.modules.WAY.viewpoints(runtime,row.id).filter(v=>Number.isInteger(v.shot)&&v.shot>0)}catch{pointError=true}
  renderCard(node,ctx,s,rows,row,points)
  if(expanded)node.querySelector('details').open=true
  if(keep)node.querySelector('.rg-save').focus({preventScroll:true})
 }
 return {update,destroy(){controller?.abort()}}
}
function renderCard(node,ctx,s,rows,row,points){
 const action=patch=>ctx.dispatch({type:'select',patch}),saved=s.saved?.includes(row.id)
 const save=button('save',saved?'Remove bookmark':'Save place',()=>ctx.dispatch({type:'save',id:row.id}),icon('save'))
 save.setAttribute('aria-pressed',String(!!saved))
 const alias=row.aliases.find(v=>/^[A-Z]{2,6}$/.test(v))
 const title=alias&&row.name.endsWith(' '+alias)?row.name.slice(0,-alias.length-1):row.name
 const head=el('div','area',area(row)+(row.campus?' campus':' · unassigned'))
 if(alias)head.append(el('span','abbr',alias))
 const body=el('article','body',head,el('h2','title',title),el('div','addr',row.address||'Address unavailable'))
 const map=s.mode==='map',point=points.find(p=>p.shot===s.shot)||points.find(p=>row.id==='4160'&&p.shot===2)||points[0]
 let hero
 if(previews.has(row.id)&&row.available&&(map||s.mode==='3d'&&innerWidth>800&&innerHeight>795)){
  const img=el('img','hero')
  img.alt=title+' · 3D model preview';img.decoding='async';img.onerror=()=>img.remove()
  img.src=new URL('./images/'+row.id+'.jpg',import.meta.url).href
  hero=img;node.append(img)
 }
 let primary
 if(!row.available)primary=el('span','held','Catalog only · No 3D model')
 else if(map)primary=button('main','Explore in 3D',()=>action({mode:'3d',shot:null}),icon('cube'),'Explore in 3D')
 else if(s.mode==='3d'&&ctx.touchOnly)primary=button('main','Expand 3D view',ctx.expandScene,icon('cube'),'Expand 3D view')
 else if(s.mode==='3d'&&point)primary=button('main','Preview exterior',()=>action({mode:'walk',shot:point.shot}),icon('walk'),'Preview exterior')
 else primary=button('main','Show on map',()=>action({mode:'map',shot:null}),icon('map'),'Show on map')
 body.append(el('div','actions',primary,save))
 const links=el('div','links')
 function link(type,name,sub,fn){
  const btn=button('row',name+' · '+sub,fn,el('span','symbol',icon(type)),el('span','text',el('strong','',name),el('small','',sub)),icon('arrow'))
  btn.dataset.kind=type;links.append(btn)
 }
 const halls=(ctx.modules?.FOOD?.halls||[]).filter(h=>h.buildingId&&catalog(rows).ids.has(h.buildingId))
 const same=halls.find(h=>h.buildingId===row.id)
 const next=near(row,halls.filter(h=>row.campus&&h.campus===row.campus&&h.confidence!=='unknown'))[0]
 const hall=same||next?.x
 const stops=near(row,(ctx.modules?.BUS?.stops||[]).filter(b=>row.campus&&b.campus===row.campus&&b.confidence!=='unknown'))
 const bus=(same&&ctx.modules.FOOD?.nearby?.(same,ctx.modules.BUS?.stops))
 const choice=stops.find(s=>s.x.id===bus?.id)||stops[0]
 const dining=hall?catalog(rows).ids.get(hall.buildingId):null
 const other=near(row,rows.filter(r=>r.id!==row.id&&r.id!==dining?.id&&r.available))
 link('food',hall?.name||'Dining',same?'Dining · At this place':hall?'Dining · ≈ '+meters(next.d)+' straight line':'Browse dining halls',()=>{
  const patch={service:'dining',hallId:hall?.id??null,stopId:null,routeId:null}
  if(dining&&dining.id!==row.id){patch.buildingId=dining.id;patch.shot=null;if(dining.campus)patch.campus=dining.campus}
  action(patch)
 })
 link('bus',choice?.x.name||'Transit',choice?'Transit · ≈ '+meters(choice.d)+' straight line':'Browse stops',()=>action({service:'transit',stopId:choice?.x.id??null,routeId:null,hallId:same?.id??s.hallId??null}))
 if(s.mode==='3d'&&points.length){
  const gallery=el('div','angles')
  for(const {shot,label} of points){
   const thumb=el('img','thumb');thumb.alt='';thumb.src=new URL('../WAY/thumb/'+row.id+'-'+shot+'.webp',import.meta.url).href
   const b=button('angle',label,()=>action({mode:'walk',shot}),thumb)
   b.title=label;gallery.append(b)
  }
  body.append(gallery)
 }
 body.append(links)
 const detail=el('details','more',el('summary','summary','Nearby places & details',icon('arrow')))
 const neighbors=el('div','near')
 for(const {x,d} of other.slice(0,3))neighbors.append(button('row',x.name+', about '+meters(d),()=>jump(ctx,x),el('span','symbol',icon(mark(x))),el('span','text',x.name),el('span','metres',meters(d))))
 if(hero){
  const compact=hero.cloneNode();compact.className='rg-compact';compact.onerror=()=>compact.remove()
  detail.append(compact)
 }
 detail.append(neighbors,el('p','ref','Building '+row.id+(row.aliases.length?' · Also known as '+row.aliases.join(', '):'')))
 detail.append(el('p','caption','Straight-line estimates only. Walking routes unavailable.'))
 body.append(detail)
 node.append(body)
}
export function mount(root,ctx){
 const node=el('div',ctx.slot==='search'?'search':'place')
 const css=document.createElement('link');css.rel='stylesheet';css.href=new URL('./reg.css',import.meta.url).href
 root.append(css,node)
 let state=ctx.getState(),rows=null,failed=false,dead=false,feed,ticket=0
 const key=ctx.assets.catalog
 if(!retrySets.has(key))retrySets.set(key,new Set())
 const clients=retrySets.get(key)
 clients.add(load)
 const retry=()=>{for(const run of clients)run()}
 const ui=(ctx.slot==='search'?finder:place)(node,ctx,retry)
 function update(s){if(dead)return;state=s;ui.update(s,rows,failed)}
 async function load(){
  if(dead)return
  const stamp=++ticket;feed?.release();failed=false;update(state)
  try{feed=acquire(ctx.assets.catalog);const result=await feed.promise;if(dead||stamp!==ticket)return;rows=result}
  catch{if(dead||stamp!==ticket)return;failed=true}
  update(state)
 }
 load()
 return {update,focus:ui.focus,showSaved:ui.showSaved,destroy(){if(dead)return;dead=true;clients.delete(load);if(!clients.size)retrySets.delete(key);ui.destroy?.();feed?.release();node.remove();css.remove()}}
}
