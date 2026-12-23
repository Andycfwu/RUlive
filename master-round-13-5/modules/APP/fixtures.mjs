// Local stand-ins. Only the catalog and runtime are real inputs here.
export function mount(root,ctx){
 const id=ctx.slot, head=document.createElement('small'), content=document.createElement('div')
 head.textContent='Preview fixture · '+id
 root.classList.add('ra-fixture');root.append(head,content)
 const abort=new AbortController(), select=patch=>ctx.dispatch({type:'select',patch})
 let rows=[],views={},state=ctx.getState(),done=false
 function button(name,fn){let b=document.createElement('button');b.textContent=name;b.onclick=fn;content.append(b)}
 function link(a){button(a.name,()=>select({campus:a.campus||state.campus,service:'explore',buildingId:a.id}))}
 function update(s){
  state=s
  if(done||id==='search')return
  content.replaceChildren()
  const a=rows.find(a=>a.id===s.buildingId)
  if(id==='place'){
   const title=document.createElement('h2');title.textContent=a?.name||s.buildingId;content.append(title)
   button(s.mode==='map'?'Explore in 3D':'View entrance',()=>select({mode:s.mode==='map'?'3d':'walk'}))
   button(s.saved.includes(s.buildingId)?'Remove bookmark':'Save place',()=>ctx.dispatch({type:'save',id:s.buildingId}))
   if(s.buildingId==='4160')button('Livingston Dining Commons',()=>select({buildingId:'4176',service:'dining'}))
  }
  if(id==='map'){content.append('Campus map pending');rows.filter(r=>r.campus===s.campus&&[s.buildingId,'4176','4160'].includes(r.id)).forEach(link)}
  if(id==='way'){
   const list=views[s.buildingId]?.views||[]
   if(!list.length)content.append('Exterior views unavailable')
   list.forEach(([name],shot)=>{if(shot)button(name,()=>select({mode:'walk',shot}))})
   button('Return to map',()=>select({mode:'map'}))
  }
  if(id==='food'){
   content.append('Menu unavailable')
   if(s.campus==='livingston')button('Livingston Dining Commons',()=>select({buildingId:'4176',hallId:'fixture-4176'}))
   button('Nearby departures',()=>select({service:'transit'}))
  }
  if(id==='bus'){content.append('Departures unavailable');button('Return',()=>ctx.dispatch({type:'back'}))}
 }
 if(id==='search'){
  const input=document.createElement('input');input.type='search';input.placeholder='Search Rutgers';input.setAttribute('aria-label','Search Rutgers')
  root.prepend(input)
  input.oninput=()=>{content.replaceChildren();const q=input.value.trim().toLowerCase()
   if(q)rows.filter(r=>r.campus&&(r.id+' '+r.name+' '+r.aliases).toLowerCase().includes(q)).slice(0,5).forEach(link)}
  input.onkeydown=e=>{if(e.key==='Enter')content.firstChild?.click()}
  content.onclick=()=>{content.replaceChildren();input.value=''}
 }
 if(['search','place','map','way'].includes(id))fetch(ctx.assets[id==='way'?'runtime':'catalog'],{signal:abort.signal}).then(r=>r.json()).then(x=>{if(id==='way')views=x.places;else rows=x;update(state)}).catch(()=>{})
 return {update,destroy(){done=true;abort.abort();root.replaceChildren();root.classList.remove('ra-fixture')}}
}
