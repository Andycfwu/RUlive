import {panelCSS} from './style.mjs'
import {stops} from './stops.mjs'
import {stopFor,boardFor,routeKey,pilot} from './adapter.mjs'
export {stops,pilot}
export {plannerDraft,offline,boardFor,stopFor,routeKey} from './adapter.mjs'

const paths={
 info:'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M12 11v5M12 7.8v.2',
 bus:'M5 18h14V6q0-3-7-3T5 6z M5 12h14M8 15h.2M16 15h.2M7 18v3M17 18v3M5 7h14',
 down:'M6 9l6 6 6-6',right:'M9 6l6 6-6 6',back:'M20 12H4m6 6-6-6 6-6',
 clock:'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M12 7v5l3 2',
 compare:'M4 8h16l-4-4M20 16H4l4 4',
 dining:'M5 3v6a3 3 0 0 0 6 0V3M8 3v18M18 3q-4 3-4 10h4M18 3v18'
}
const campusNames={livingston:'Livingston',busch:'Busch',cook:'Cook',douglass:'Douglass','college-avenue':'College Avenue'}
const time=ms=>ms?new Intl.DateTimeFormat('en-US',{timeZone:'America/New_York',hour:'numeric',minute:'2-digit'}).format(ms):'—'
const statuses={
  unavailable:['Departures unavailable','No timetable or predictions are connected.'],
  empty:['No departures listed','An empty board doesn’t confirm a service gap.'],
  'no-service':['No scheduled service','The test schedule has no trips in this window.'],
  unmatched:['Stop or route unmatched','This record can’t be tied to the selected stop.'],
  stale:['Prediction expired','The last observation is over 90 seconds old.'],
  loading:['Checking sample data…','']
}

export function mount(root,ctx){
  const doc=root.ownerDocument
  const el=(tag,cls,text)=>{const n=doc.createElement(tag);if(cls)n.className=cls;if(text!=null)n.textContent=text;return n}
  function icon(name){
    const svg=doc.createElementNS('http://www.w3.org/2000/svg','svg')
    svg.setAttribute('viewBox','0 0 24 24');svg.setAttribute('aria-hidden','true')
    const path=doc.createElementNS(svg.namespaceURI,'path');path.setAttribute('d',paths[name])
    svg.append(path);return svg
  }
  const style=el('style')
  // Bundle trusted scoped styles synchronously so a remount never paints raw SVGs.
  style.textContent=panelCSS
  const panel=el('section','ru-bus');panel.setAttribute('aria-label','Transit')
  const body=el('div','rb-content')
  panel.append(style,body);root.append(panel)
  let state,key,board,disposed=false,request,comparing=false,showInfo=false
  const send=patch=>{if(!disposed)ctx.dispatch({type:'select',patch})}
  function button(key,cls,label,fn){
    const b=el('button',cls);b.type='button';b.dataset.focus=key;b.setAttribute('aria-label',label)
    b.addEventListener('click',fn);return b
  }
  function returnControl(parent=body){
    if(body.closest('.ra-card')||(!state.hallId&&state.buildingId!=='4176'))return
    const b=button('dining','rb-return','Back to dining',()=>state.hallId?ctx.dispatch({type:'back'}):send({service:'dining',stopId:null,routeId:null}))
    b.append(icon('dining'),'Back to dining');parent.append(b)
  }
  function notice(title,text){
    const n=el('div','rb-notice');n.setAttribute('role','status')
    const copy=el('div');copy.append(el('strong','',title))
    if(text)copy.append(el('span','rb-secondary',text))
    n.append(icon('clock'),copy);body.append(n)
  }
  function directory(){
    const list=stops.filter(s=>s.campus===state.campus)
    body.append(el('h2','',campusNames[state.campus]?campusNames[state.campus]+' stops':'Stop directory'))
    if(state.stopId)notice('Stop unavailable','Choose a listed stop on this campus.')
    else if(!list.length)notice('No stops listed','Select a campus to browse stops.')
    else body.append(el('p','rb-secondary',state.demo===true?'Select a stop for synthetic examples.':'Static directory · Departures unavailable'))
    const items=el('div','rb-list')
    for(const s of list){
      const b=button('stop-'+s.id,'rb-option',s.name,()=>send({stopId:s.id,routeId:null}))
      const tile=el('span','rb-tile');tile.append(icon('bus'))
      const text=el('span','rb-label')
      text.append(el('strong','',s.name),el('span','rb-secondary',s.lon===null?'Location under review':s.routes.slice(0,4).join(' · ')+(s.routes.length>4?' +'+(s.routes.length-4):'')))
      b.append(tile,text,icon('right'));items.append(b)
    }
    body.append(items)
    if(list.length)body.append(el('p','rb-source','Dec 2026 · Rutgers TripShot · © OpenStreetMap contributors'))
  }
  function filter(stop){
    const row=el('div','rb-filters');row.setAttribute('role','group');row.setAttribute('aria-label','Static routes at this stop')
    const current=state.routeId
    for(const code of ['All routes',...stop.routes]){
      const id=code==='All routes'?null:routeKey(code)
      const b=button('filter-'+id,'rb-chip',code,()=>send({routeId:id}))
      b.textContent=code;b.setAttribute('aria-pressed',String((current??null)===id));row.append(b)
    }
    body.append(row)
  }
  function otherStops(s,route){
    const others=stops.filter(t=>t.campus===s.campus&&t.id!==s.id&&t.routes.some(n=>routeKey(n)===route))
    const group=el('div','rb-shared')
    group.append(el('strong','',others.length?'Also listed on '+route.replaceAll('-',' '):'No other listed stops on this campus'))
    for(const t of others){
      const b=button('other-'+t.id,'rb-other','Select '+t.name,()=>send({stopId:t.id,routeId:route}))
      b.append(el('span','',t.name),icon('right'));group.append(b)
    }
    body.append(group)
  }
  function details(s){
    const info=el('div','rb-info')
    info.append(el('strong','',s.id===pilot?'Stop, shelter & nearby places':'Stop location & source'))
    if(s.platformId)info.append(el('p','', 'The pin marks a mapped platform. The exact boarding point and access are unverified.'))
    else info.append(el('p','', 'Location under review. No map pin or boarding point confirmed.'))
    if(s.id===pilot){
      info.append(el('p','', 'The Rockafeller Road shelter sits on the lawn side, 4.3 m back from the curb. The shelter and stop are separate.'),
        el('p','','Livingston Dining Commons and Livingston Student Center are nearby destinations. The Student Center also has a separate stop.'))
    }
    info.append(el('p','', 'Static stop and route list · Dec 2026. Routes may vary by day. Rutgers TripShot stop '+s.providerId+' · © OpenStreetMap contributors.'))
    body.append(info)
  }
  function compare(rows){
    const grid=el('table','rb-table'),head=el('thead'),tr=el('tr')
    grid.setAttribute('aria-label','Synthetic departures in Eastern time')
    for(const str of ['Route','Scheduled','Predicted'])tr.append(el('th','',str))
    head.append(tr);grid.append(head)
    const tb=el('tbody')
    for(const r of rows){
      const t=el('tr');t.append(el('th','',r.routeId),el('td','',time(r.scheduled)),el('td','',r.stale?'Expired':time(r.predicted)));tb.append(t)
    }
    grid.append(tb);body.append(grid,el('p','rb-secondary','Synthetic times · Eastern time'))
  }
  function selected(s){
    const title=button('change','rb-change','Change stop, '+s.name,()=>send({stopId:null,routeId:null}))
    const heading=el('h2');title.append(el('span','',s.name),icon('down'));heading.append(title)
    body.append(heading)
    const route=state.routeId
    const match=!route||s.routes.some(n=>routeKey(n)===route)
    const rows=(board.rows||[]).filter(r=>!route||r.routeId===route)
    const demo=state.demo===true
    const intro=demo?'Synthetic times · Eastern time':route&&match?'Static route list · Dec 2026':'Static routes · Dec 2026'
    body.append(el('p','rb-secondary',intro))
    if(!demo||route||!rows.length)filter(s)
    if(!match)notice('Route not listed here','Keep this stop and choose another route.')
    else if(!rows.length){
      const kind=board.kind==='sample'?'empty':board.kind
      notice(...(statuses[kind]||statuses.unavailable))
    } else {
      for(const r of rows){
        const b=button('route-'+r.routeId,'rb-trip',(route?'Show all routes':'Isolate '+r.routeId)+' · '+r.toward,()=>send({routeId:route?null:r.routeId}))
        const badge=el('span','rb-code',r.routeId);badge.dataset.route=r.routeId
        const label=el('span','rb-label')
        const stamp=r.predicted?'Predicted · '+r.age+'s old':r.stale?'Scheduled · stale '+r.age+'s':'Scheduled'
        const status=el('span','rb-secondary',stamp)
        b.setAttribute('aria-label',b.getAttribute('aria-label')+' · Synthetic · '+stamp+' · '+time(r.predicted??r.scheduled)+' Eastern')
        if(r.predicted)status.title='Observation age '+r.age+' seconds'
        label.append(el('strong','',r.toward),status)
        b.append(badge,label,el('span','rb-time',time(r.predicted??r.scheduled)))
        body.append(b)
      }
      if(board.stale)body.append(el('p','rb-secondary','Stale predictions hidden after 90 seconds.'))
      if(board.unmatched||board.invalid)body.append(el('p','rb-secondary','Unmatched or invalid entries hidden.'))
      const toggle=button('compare','rb-primary','Compare departures',()=>{comparing=!comparing;render()})
      toggle.setAttribute('aria-expanded',String(comparing))
      if(comparing)toggle.setAttribute('aria-label','Hide comparison')
      toggle.append(icon('compare'),el('span','rb-full',comparing?'Hide comparison':'Compare departures'),el('span','rb-short',comparing?'Hide times':'Compare'))
      const actions=el('div','rb-actions')
      actions.append(toggle);returnControl(actions);body.append(actions)
      if(comparing)compare(rows)
    }
    if(!demo&&match&&route)otherStops(s,route)
    if(!s.platformId)body.append(el('p','rb-warning','Map pin withheld · Platform under review'))
    if(!body.querySelector('.rb-actions'))returnControl()
  }
  function render(){
    const focus=doc.activeElement,within=body.contains(focus),id=within?focus.dataset.focus:null
    const s=stopFor(state.stopId,state.campus)
    const scroll=body.scrollTop
    body.replaceChildren()
    const tag=el('div','rb-meta')
    tag.append(el('span','',s?'Transit · Departures':'Transit · Directory'),el('span','rb-badge',state.demo===true?'Demo':'Offline'))
    if(s){
      const about=button('about','rb-about','Stop location and source',()=>{showInfo=!showInfo;render()})
      about.setAttribute('aria-expanded',String(showInfo));about.append(icon('info'));tag.append(about)
    }
    body.append(tag)
    if(showInfo&&s)details(s)
    if(s)selected(s)
    else {directory();returnControl()}
    if(within){
      const options=[...body.querySelectorAll('button')]
      const target=options.find(b=>b.dataset.focus===id)||options.find(b=>b.dataset.focus==='filter-'+state.routeId)||options.find(b=>b.dataset.focus==='change')||options[0]
      target?.focus({preventScroll:true})
      if(target&&target.dataset.focus!==id)target.scrollIntoView({block:'nearest'})
      if(target?.dataset.focus===id)body.scrollTop=scroll
    }
  }
  function update(next){
    if(disposed)return
    if(next.service!=='transit'){
      key=null;request?.abort();panel.hidden=true;return
    }
    panel.hidden=false
    const signature=JSON.stringify([next.campus,next.stopId,next.demo===true])
    const changed=signature!==key
    const redraw=changed||next.routeId!==state?.routeId||next.hallId!==state?.hallId||next.buildingId!==state?.buildingId
    state={...next}
    if(!redraw)return
    if(changed){
      request?.abort();key=signature;comparing=false;showInfo=false
      board={kind:'unavailable'}
      const stop=stopFor(next.stopId,next.campus)
      if(stop&&next.demo===true){
        request=new AbortController()
        const {signal}=request
        board={kind:'loading'}
        boardFor(stop,true,signal,ctx.busDemoAdapter).then(data=>{
          if(signal.aborted||disposed)return
          board=data;render()
        })
      }
    }
    render()
  }
  update(ctx.getState())
  return {update,destroy(){disposed=true;request?.abort();panel.remove()}}
}
