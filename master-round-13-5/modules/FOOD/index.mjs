import {halls} from './halls.mjs'
import {meals,mealFor,links,selected,nearby,destination} from './adapter.mjs'
import {style} from './style.mjs'
export {halls}
export {paths,links,normalize} from './adapter.mjs'

const campusName={livingston:'Livingston',busch:'Busch',cook:'Cook',douglass:'Douglass','college-avenue':'College Avenue'}
const symbols={
  fork:'M4 3v5a3 3 0 0 0 6 0V3 M7 3v18 M20 3c-3 1-5 5-5 10h5 M20 3v18',
  bus:'M6 4h12q3 0 3 3v9q0 2-2 2H5q-2 0-2-2V7q0-3 3-3ZM3 12h18M9 4v8m6-8v8M6 18v2m12-2v2M7 15h.1M17 15h.1',
  next:'M9 6l6 6-6 6',down:'M6 9l6 6 6-6',open:'M7 17 18 6M8 6h10v10',
  dish:'M3 11a9 9 0 0 0 18 0ZM8 20h8M8 7l1-3m4 3 1-3',
  note:'M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0M12 11v5m0-9v.1'
}
const cap=s=>s[0].toUpperCase()+s.slice(1)
export function mount(root,ctx){
  const doc=root.ownerDocument, el=(tag,cls,text)=>{
    const e=doc.createElement(tag)
    if(cls)e.className=cls
    if(text)e.textContent=text
    return e
  }
  function icon(id){
    const svg=doc.createElementNS('http://www.w3.org/2000/svg','svg')
    const p=doc.createElementNS(svg.namespaceURI,'path')
    p.setAttribute('d',symbols[id]);svg.setAttribute('viewBox','0 0 24 24');svg.setAttribute('aria-hidden','true');svg.append(p)
    return svg
  }
  const box=el('section','ru-food'),css=el('style','',style)
  box.setAttribute('aria-label','KnightBite dining')
  root.append(css,box)
  let dead=false,state,meal='lunch',signature,choosing=false
  function button(cls,name,key,fn){
    const e=el('button',cls,name)
    e.type='button';e.dataset.key=key;e.onclick=()=>{if(!dead)fn()}
    return e
  }
  function select(h,campus){
    const patch=destination(h,campus)
    if(!patch.campus)return
    choosing=false;meal='lunch';signature=null
    ctx.dispatch({type:'select',patch})
    if(!dead)box.querySelector('[data-key=change]')?.focus({preventScroll:true})
  }
  function list(active){
    const heading=el('div','food-top','KnightBite')
    if(active)heading.append(button('food-text','Cancel','cancel',()=>{choosing=false;draw('change')}))
    box.append(heading,el('h2','',state.hallId&&!active?'Choose a matching hall':'Choose a dining hall'))
    const order=[...halls].sort((a,b)=>Number(b.campusOptions.includes(state.campus))-Number(a.campusOptions.includes(state.campus)))
    for(const h of order){
      const item=el('div','food-choice')
      const label=el('div','food-label',h.name)
      label.append(el('small','',h.id==='atrium'?'Inside College Avenue Student Center':h.id==='neilson'?'Cook / Douglass · Shared location':campusName[h.campus]+' · '+h.address))
      if(h.campus){
        const b=button('food-row','','hall-'+h.id,()=>select(h,state.campus))
        b.append(icon('fork'),label,icon('next'));item.append(b)
      }else{
        const row=el('div','food-row');row.append(icon('fork'),label)
        const options=el('div','food-options')
        for(const c of h.campusOptions){
          const b=button('food-soft',campusName[c],'hall-'+h.id+'-'+c,()=>select(h,c))
          b.setAttribute('aria-label','View Neilson on '+campusName[c]+' map');options.append(b)
        }
        item.append(row,options)
      }
      box.append(item)
    }
  }
  function panel(h){
    const demo=state.demo===true
    const data=mealFor(h.id,meal,demo)
    const title=el('div','food-top','KnightBite')
    title.append(el('span',demo?'food-demo':'food-static',demo?'Demo':'Offline'))
    const heading=el('h2')
    const change=button('food-change',h.name,'change',()=>{choosing=true;draw('cancel')})
    change.setAttribute('aria-label',h.name+' · Change dining hall')
    change.append(icon('down'));heading.append(change)
    const sub=h.id==='atrium'?'Inside College Avenue Student Center':h.id==='neilson'?'Cook / Douglass · Shared location':h.address
    box.append(title,heading)
    if(!demo||['atrium','neilson'].includes(h.id))box.append(el('p','food-sub',sub))
    const group=el('div','food-tabs')
    group.setAttribute('role','group');group.setAttribute('aria-label','Meal')
    for(const m of meals){
      const b=button('',cap(m),m,()=>{meal=m;draw(m)})
      b.setAttribute('aria-pressed',String(m===meal));group.append(b)
    }
    const body=el('div','food-body')
    body.setAttribute('role','status');body.setAttribute('aria-live','polite')
    if(demo){
      const date=new Intl.DateTimeFormat('en-US',{month:'short',day:'numeric',year:'numeric',timeZone:'UTC'}).format(new Date(data.date))
      title.lastChild.textContent='Demo · '+date
    }
    if(data.status!=='highlights'){
      const note=el('div','food-note')
      note.append(icon('note'),el('span','',{
        unavailable:cap(meal)+' menu unavailable. Service is unconfirmed.',
        'no-service':'No breakfast service in this demo.',
        partial:'Partial dinner menu. Some items are missing.'
      }[data.status]));body.append(note)
    }
    for(const dish of data.items){
      const row=el('div','food-item'),badge=el('span','food-tile'),label=el('div','food-label',dish.name)
      badge.append(icon('dish'));label.append(el('small','',dish.station))
      row.append(badge,label);body.append(row)
    }
    box.append(group,body)
    const url=links(h.id,ctx.assets?.knightBiteOrigin)
    if(url){
      const actions=el('div','food-actions')
      for(const [k,label] of [['menu','Full menu'],['plate','My plate']]){
        const a=el('a',k==='menu'?'food-primary':'food-soft',label)
        a.href=url[k];a.rel='noopener noreferrer';a.target='_blank'
        a.setAttribute('aria-label',label+' in KnightBite (opens a new tab)')
        a.append(icon('open'));actions.append(a)
      }
      box.append(actions)
    }else box.append(el('p','food-disabled','Full menu and plate links unavailable'))
    const stop=nearby(h,ctx.modules?.BUS?.stops)
    const transit=button('food-transit',stop?stop.name:'Browse transit stops','transit',()=>{
      const patch={service:'transit',hallId:h.id,buildingId:h.buildingId,stopId:stop?.id??null,routeId:null}
      ctx.dispatch({type:'select',patch})
    })
    if(stop){
      const label=el('span','',stop.name)
      label.append(el('small','food-approx',stop.confidence==='inferred'?'Nearby transit · Approximate location':'Nearby transit'))
      transit.replaceChildren(label)
    }
    transit.prepend(icon('bus'));box.append(transit)
  }
  function draw(focus){
    if(dead)return
    const active=selected(state)
    box.replaceChildren()
    if(choosing||!active)list(active)
    else panel(active)
    if(focus)box.querySelector('[data-key="'+focus+'"]')?.focus({preventScroll:true})
  }
  function update(s){
    if(dead)return
    const key=JSON.stringify([s.hallId,s.buildingId,s.campus,s.demo,s.service,ctx.assets?.knightBiteOrigin,ctx.modules?.BUS?.stops?.length])
    if(key===signature)return
    const prev=state
    state={...s};signature=key
    if(prev?.hallId!==s.hallId||prev?.buildingId!==s.buildingId||prev?.service!==s.service)choosing=false
    if(prev?.hallId!==s.hallId||prev?.buildingId!==s.buildingId||prev?.demo!==s.demo)meal='lunch'
    const focus=box.contains(doc.activeElement)
    draw(focus?'change':null)
  }
  update(ctx.getState())
  return {update,destroy(){dead=true;box.replaceChildren();box.remove();css.remove()}}
}
export {nearby} from './adapter.mjs'
