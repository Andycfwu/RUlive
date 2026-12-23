import {acquire,contains,intersects,servicePoints,visible} from './data.mjs'
import {layout,background} from './paint.mjs'
import {node,icon,button,css} from './ui.mjs'

const limit=(x,a,b)=>Math.max(a,Math.min(b,x))
const palette={building:'#475d76',hall:'#475d76',book:'#76599b',food:'#b3672c',bus:'#266b9d'}
function category(name){
 if(/library/i.test(name))return 'book'
 if(/dining (hall|commons)/i.test(name))return 'food'
 if(/hall|school|college|classroom/i.test(name))return 'hall'
 return 'building'
}
function focusPin(b){return {id:b.id,name:b.name,point:b.point,kind:'building',building:b}}
function score(b,center){return (b.id===center?100:0)+(/student center|dining (hall|commons)|library/i.test(b.name)?20:0)+(/hall|school|apartments/i.test(b.name)?4:0)+Math.log(b.area+1)}
export function mount(root,ctx){
 const el=node(root,'div','ru-map12')
 // The host owns these panels. Read only their visible insets if the APP shell is present.
 const host=root.closest('.ru-app')
 const sheet=host?.querySelector('.ra-card'),chips=host?.querySelector('.ra-services')
 node(el,'style','',css)
 const canvas=node(el,'canvas','ground')
 canvas.tabIndex=0;canvas.setAttribute('role','application')
 canvas.setAttribute('aria-label','Campus map. Arrow keys pan, plus or minus zoom, Home fits the selection, 0 shows campus. Tab to choose labeled places.')
 const screen=canvas.getContext('2d',{alpha:false}),scratch=document.createElement('canvas'),test=document.createElement('canvas').getContext('2d')
 const labels=node(el,'div','labels')
 const controls=node(el,'div','tools')
 button(controls,'Show campus · North up','north',()=>fit(true))
 const zoomGroup=node(controls,'div','zoom')
 const plus=button(zoomGroup,'Zoom in','plus',()=>zoom(1.42))
 const minus=button(zoomGroup,'Zoom out','minus',()=>zoom(1/1.42))
 button(controls,'Fit selected place','fit',()=>fit())
 const credit=node(el,'div','credit','Rutgers GIS · NJOGIS · USGS · © OpenStreetMap contributors')
 const note=node(el,'div','status');note.setAttribute('role','status');note.hidden=true
 const view={w:0,h:0,z:1,e:0,n:0},pressed=new Map(),nodes=new Map()
 let state,active,service=[],chosen,loaded,ticket,dead=false,pending=0,dpr=1,frame,buffer,box,key='',generation=0,autoFit=true
 const report=(text,again=false)=>{
  note.replaceChildren();note.hidden=!text;note.textContent=text
  if(again)button(note,'Retry map','retry',()=>load(state.campus)).textContent='Try again'
 }
 function toScreen([e,n]){return [view.w/2+(e-view.e)*view.z,view.h/2-(n-view.n)*view.z]}
 function toMap(x,y){return [view.e+(x-view.w/2)/view.z,view.n-(y-view.h/2)/view.z]}
 function clamp(){
  const r=loaded.extent
  view.e=limit(view.e,r[0]-180,r[2]+180);view.n=limit(view.n,r[1]-180,r[3]+180)
 }
 function scaleMin(){
  const [x,y,X,Y]=loaded.extent
  return Math.min(.18,(view.w-box.left-box.right)/(X-x+70),(view.h-box.top-box.end)/(Y-y+70))*.8
 }
 function place(point,x,y){
  view.e=point[0]-(x-view.w/2)/view.z
  view.n=point[1]+(y-view.h/2)/view.z
 }
 function fit(all=false){
  if(!loaded||!box)return
  autoFit=!all
  const b=all?null:active
  const r=all||(!b&&!chosen)?loaded.extent:b?.box
  const v=all?null:chosen
  const a=v?.point??(r?[(r[0]+r[2])/2,(r[1]+r[3])/2]:loaded.origin)
  const w=Math.max(50,view.w-box.left-box.right),h=Math.max(60,view.h-box.top-box.end)
  let z=box.small?Math.min(1.67,w/213,h/156):2.08
  if(r&&!v)z=Math.min(w/(r[2]-r[0]+70),h/(r[3]-r[1]+70))
  else if(b&&v?.kind!=='bus'){
   z=Math.min(z,(w-(box.small?46:32))/(b.box[2]-b.box[0]+8),(h-58)/(b.box[3]-b.box[1]+8))
  }
  view.z=limit(z,scaleMin(),10)
  let x=box.x,y=box.y
  if(!box.small&&v){x=Math.round(view.w*.6);x=Math.max(x,box.left+Math.min(180,w*.4));y=Math.round(view.h*.485)}
  if(box.small&&v){
   x=Math.min(x,(view.w-56)/2+15)
   const extent=b&&v.kind!=='bus'?Math.max(1,a[1]-b.box[1]):0
   const clearance=h<165?66:95
   if(extent)view.z=Math.min(view.z,Math.max(.14,(h-clearance-7)/extent))
   if(b&&v.kind!=='bus'){
    const dx=Math.max(a[0]-b.box[0],b.box[2]-a[0])
    view.z=Math.min(view.z,(x-16)/Math.max(1,dx),(view.w-x-65)/Math.max(1,dx),Math.max(1,h*.55)/(b.box[3]-a[1]+1))
   }
   y=limit(box.y+2,box.top+clearance,Math.max(box.top+clearance,view.h-box.end-extent*view.z-5))
  }
  // Leave the neighboring dining hall in view when the sheet leaves enough room.
  if(box.small&&h>222&&v?.id==='4160'&&state.service==='explore'){
   y=box.top+h*.46
   view.z=Math.min(view.z,h/181)
  }
  place(a,x,y)
  buffer=null;schedule()
 }
 function pan(dx,dy){
  if(!loaded)return
  autoFit=false;view.e-=dx/view.z;view.n+=dy/view.z;clamp();schedule()
 }
 function zoom(k,x=box?.x,y=box?.y,fromX=x,fromY=y){
  if(!loaded||!box)return
  autoFit=false
  const p=toMap(fromX,fromY)
  view.z=limit(view.z*k,scaleMin(),10);place(p,x,y);clamp();schedule()
 }
 function choose(p){
  if(p.kind==='bus'&&!p.building){
   ctx.dispatch({type:'select',patch:{service:'transit',stopId:p.id,routeId:null}});return
  }
  const b=p.building
  if(!b?.name||!b.owner)return
  const dining=p.kind==='food'&&p.id!==b.id
  ctx.dispatch({type:'select',patch:{campus:b.owner,buildingId:b.id,service:dining?'dining':'explore',hallId:dining?p.id:null,stopId:null,routeId:null,shot:null}})
 }
 function pick(x,y){
  if(!loaded||!frame)return
  const p=toMap(x,y)
  const stack=frame.buildings.filter(b=>contains(b,p,test))
  // Ambiguous overlaps and held silhouettes have no click target.
  if(stack.length!==1||!stack[0].name)return
  const b=stack[0],pin=service.find(a=>a.building===b)
  choose(pin||focusPin(b))
 }
 function paintLabels(){
  const {w,h,z}=view
  const sm=box.small
  const occupied=[[0,0,w,sm?box.top:103],[0,h-box.end,w,h],[w-(sm?63:81),sm?box.top:h/2-116,w,sm?box.top+(h-box.end-box.top<208?106:210):h/2+116]]
  if(!sm)occupied.push([0,0,box.left,Math.max(640,h-100)])
  const seen=new Set(),font=getComputedStyle(el).fontFamily
  function label(p,main){
   const [x,y]=toScreen(p.point)
   if(x<0||y<0||x>w||y>h)return
   const kind=p.kind,t=p.approx?(main?p.name+' · Approx.':'≈ '+p.name):p.name
   test.font=(main?'700 ':'650 ')+(sm?(main?13:12):(main?15:14))+'px '+font
   const width=Math.min(main?(sm?w-84:Math.min(400,w-box.left-120)):sm?182:277,Math.ceil(test.measureText(t).width)+(main?36:43))
   const tip=main?(sm?(h-box.top-box.end<165?64:92):100):0
   let a=main?Math.round(x-width/2):Math.round(x-(sm?11:12)),b=main?Math.round(y-tip):Math.round(y-22)
   if(main&&!autoFit&&(y-tip<box.top-10||x<(sm?0:box.left)||y>h-box.end||x>w-(sm?64:82)))return
   if(main){
    const maxX=w-((sm&&y<335)?65:12)
    a=limit(a,8,Math.max(8,maxX-width))
   }
   const rect=[a-3,b-2,a+width+3,main?y+6:b+46]
   if(!main&&(a<6||a+width>w-5||occupied.some(r=>intersects(r,rect))))return
   occupied.push(rect)
   const id=(main?'selected:':'')+kind+':'+p.id
   seen.add(id)
   let btn=nodes.get(id)
   if(!btn){
    btn=button(labels,(main?'Center on ':'Select ')+t,main?'selected':kind,()=>main?fit():choose(p))
    btn.dataset.id=p.id;btn.dataset.kind=kind
    if(main){
     node(btn,'span','bubble',t)
     node(btn,'span','tear').append(icon(kind,23))
    }else{
     const badge=node(btn,'span','badge')
     badge.style.setProperty('--badge',palette[kind]);badge.append(icon(kind,15))
     const title=node(btn,'span','labelText',t)
     Object.assign(title.style,{overflow:'hidden',textOverflow:'ellipsis'})
    }
    nodes.set(id,btn)
   }
   btn.style.width=width+'px'
   btn.style.transform='translate3d('+a+'px,'+b+'px,0)'
   if(main)btn.lastChild.style.marginLeft=(2*(x-(a+width/2)))+'px'
  }
  if(chosen)label(chosen,true)
  if(state.service==='explore'){
   const rows=frame.buildings.filter(b=>b.name&&b!==active&&b.owner===loaded.campus&&(b.area*z*z>330||score(b,loaded.origin[2])>26))
   rows.sort((a,b)=>score(b,loaded.origin[2])-score(a,loaded.origin[2])||a.id.localeCompare(b.id))
   for(const b of rows.slice(0,65)){
    if(seen.size>=(sm?5:16))break
    const p=focusPin(b);p.kind=category(b.name)
    if(b.id==='4176')p.name='Dining Commons'
    label(p,false)
   }
  }else{
   for(const p of service)if(p!==chosen)label(p,false)
  }
  for(const [k,n] of nodes)if(!seen.has(k)){n.remove();nodes.delete(k)}
 }
 // Keep the building index interactive while visible surface tiles arrive.
 let painting=null
 function fillVisible(){
  const missing=frame.cells.filter(c=>!c.ready)
  canvas.setAttribute('aria-busy',String(!!missing.length))
  if(!missing.length){painting=null;return}
  const stamp=missing.map(c=>c.key).join(',')
  if(painting===stamp)return
  painting=stamp
  const start=generation
  Promise.all(missing.map(c=>c.load())).then(()=>{
   if(dead||start!==generation||painting!==stamp)return
   painting=null;buffer=null;schedule()
  }).catch(()=>{
   if(!dead&&start===generation&&painting===stamp)report('Some map details could not load.',true)
  })
 }
 function render(){
  pending=0
  if(dead||!loaded||!box)return
  const {w,h,z,e,n}=view,pad=108
  try{
   if(!buffer||buffer.z!==z||Math.max(Math.abs(e-buffer.e),Math.abs(n-buffer.n))*z>pad-1){
    frame=background(scratch,loaded,active,view,pad,dpr);buffer={e,n,z}
   }
   const u=Math.round((pad+(e-buffer.e)*z)*dpr),v=Math.round((pad-(n-buffer.n)*z)*dpr)
   screen.drawImage(scratch,u,v,canvas.width,canvas.height,0,0,canvas.width,canvas.height)
   paintLabels()
   plus.disabled=z>=10;minus.disabled=z<=scaleMin()+1e-8
   controls.hidden=false;canvas.dataset.campus=loaded.campus;canvas.dataset.selected=active?.id||''
   canvas.dataset.view=[e,n,z].join(',')
   canvas.dataset.servicePins=String(service.length)
   fillVisible()
  }catch(err){fail()}
 }
 function schedule(){if(!dead&&!pending)pending=requestAnimationFrame(render)}
 function resize(){
  const w=el.clientWidth,h=el.clientHeight
  if(!w||!h||dead)return
  dpr=Math.min(2,window.devicePixelRatio||1)
  const top=el.getBoundingClientRect().top
  const bottom=sheet?.offsetHeight?sheet.getBoundingClientRect().top-top:0
  const toolbar=chips?.offsetHeight?chips.getBoundingClientRect().bottom-top:0
  box=layout(w,h,bottom,toolbar);Object.assign(view,{w,h})
  el.classList.toggle('small',box.small);el.classList.toggle('short',h-box.end-box.top<208)
  el.classList.toggle('compactPin',box.small&&h-box.end-box.top<165)
  el.style.setProperty('--map-tools',(box.top+6)+'px')
  el.style.setProperty('--map-x',box.x+'px');el.style.setProperty('--map-mid',box.y+'px')
  el.style.setProperty('--map-credit',(h-box.end+2)+'px')
  const cw=Math.round(w*dpr),ch=Math.round(h*dpr)
  if(canvas.width!==cw||canvas.height!==ch){canvas.width=cw;canvas.height=ch;buffer=null}
  if(!loaded){
   screen.fillStyle='#dcebd7';screen.fillRect(0,0,canvas.width,canvas.height)
  }else{if(autoFit)fit();cancelAnimationFrame(pending);render()}
 }
 function select(){
  if(!loaded)return
  const b=loaded.byId.get(state.buildingId)
  active=b?.name&&b.owner===state.campus?b:null
  service=servicePoints(loaded,ctx.modules,state.service).pins
  const dining=state.service==='dining',bus=state.service==='transit'
  const wanted=dining?state.hallId:bus?state.stopId:null
  const selected=service.find(p=>p.id===wanted)
  if(dining&&selected)active=selected.building
  chosen=selected||(!wanted&&active?focusPin(active):null)
  report(wanted&&!selected?'No confirmed map pin. Use the list.':!active&&!chosen&&state.buildingId?'No confirmed footprint for this place.':'')
  for(const n of nodes.values())n.remove()
  nodes.clear();buffer=null;fit()
 }
 function clear(){
  painting=null;frame=loaded=buffer=active=chosen=null;pressed.clear()
  controls.hidden=true;delete canvas.dataset.servicePins;delete canvas.dataset.campus;delete canvas.dataset.selected;delete canvas.dataset.view
  nodes.clear();labels.replaceChildren();screen.fillStyle='#dcebd7';screen.fillRect(0,0,canvas.width,canvas.height)
 }
 function fail(){clear();canvas.setAttribute('aria-busy','false');report('Campus map unavailable.',true)}
 async function load(campus){
  const serial=++generation
  ticket?.release();ticket=null;clear()
  canvas.setAttribute('aria-busy','true')
  report('Loading map…')
  try{
   ticket=acquire(ctx.assets?.mapBase,campus)
   const m=await ticket.promise
   if(dead||serial!==generation)return
   loaded=m;select()
  }catch{if(!dead&&serial===generation)fail()}
 }
 function update(s){
  if(dead)return
  const next=[s.campus,s.buildingId,s.service,s.hallId,s.stopId].join('|')
  state=s
  if(next===key&&(!s.mode||s.mode==='map'))return
  key=next
  if(s.mode&&s.mode!=='map'){generation++;ticket?.release();ticket=null;clear();key='';return}
  if(loaded?.campus===s.campus)select();else load(s.campus)
 }
 const position=e=>{const r=canvas.getBoundingClientRect();return [e.clientX-r.left,e.clientY-r.top]}
 function gesture(){
  const [a,b]=pressed.values()
  return [(a[0]+b[0])/2,(a[1]+b[1])/2,Math.max(1,Math.hypot(b[0]-a[0],b[1]-a[1]))]
 }
 let anchor=null,fromLabel=null
 labels.onpointerdown=canvas.onpointerdown=e=>{
  if(e.button!==0||!loaded)return
  fromLabel=e.target.closest('.labels button')
  canvas.focus({preventScroll:true});canvas.setPointerCapture(e.pointerId)
  pressed.set(e.pointerId,position(e));anchor=pressed.size===1?position(e):null
 }
 canvas.onpointermove=e=>{
  const old=pressed.get(e.pointerId)
  if(!old)return
  const two=pressed.size>=2,prev=two?gesture():null
  const p=position(e);pressed.set(e.pointerId,p)
  if(two){const [x,y,d]=gesture();zoom(d/prev[2],x,y,prev[0],prev[1]);return}
  if(anchor&&Math.hypot(anchor[0]-p[0],anchor[1]-p[1])<5)return
  pan(p[0]-(anchor||old)[0],p[1]-(anchor||old)[1]);anchor=null
 }
 canvas.onpointerup=e=>{
  if(pressed.has(e.pointerId)&&anchor&&pressed.size===1){
   const [x,y]=position(e)
   if(Math.hypot(x-anchor[0],y-anchor[1])<6){if(fromLabel)fromLabel.click();else pick(x,y)}
  }
  pressed.delete(e.pointerId);anchor=null
 }
 canvas.onlostpointercapture=canvas.onpointercancel=e=>{pressed.delete(e.pointerId);anchor=null}
 el.addEventListener('wheel',e=>{e.preventDefault();zoom(Math.exp(-limit(e.deltaY*(e.deltaMode?16:1),-240,240)*.0028),...position(e))},{passive:false})
 canvas.onkeydown=e=>{
  const step=e.shiftKey?180:58
  const fn={ArrowLeft:()=>pan(step,0),ArrowRight:()=>pan(-step,0),ArrowDown:()=>pan(0,-step),ArrowUp:()=>pan(0,step),'+':()=>zoom(1.4),'=':()=>zoom(1.4),'-':()=>zoom(1/1.4),Home:()=>fit(),'0':()=>fit(true),Enter:()=>pick(box.x,box.y)}[e.key]
  if(fn&&!e.altKey&&!e.metaKey&&!e.ctrlKey){e.preventDefault();fn()}
 }
 let resizeFrame=0
 const observer=new ResizeObserver(()=>{cancelAnimationFrame(resizeFrame);resizeFrame=requestAnimationFrame(resize)})
 for(const target of [el,sheet,chips])if(target)observer.observe(target)
 resize()
 return {update,destroy(){
  if(dead)return
  dead=true;generation++;observer.disconnect();cancelAnimationFrame(resizeFrame);ticket?.release();cancelAnimationFrame(pending)
  clear();scratch.width=canvas.width=0;el.remove()
 }}
}
