import {stops} from './stops.mjs'

export const stopFor = (id,campus) => stops.find(s=>s.campus===campus && s.id===id) ?? null
export const routeKey = name => name.replaceAll(' ','-')
export const pilot = 'livingston-plaza'

// No external channel is installed. Only accept an explicitly synthetic source in demo mode.
export const offline = Object.freeze({read(){return {kind:'unavailable'}}})
export async function boardFor(stop, demo, signal, source){
  if(!stop)return {kind:'missing'}
  if(demo!==true)return offline.read()
  try {
    const adapter=source??(await import('./demo.mjs')).demoAdapter
    if(signal.aborted || adapter?.synthetic!==true)return offline.read()
    const raw=await adapter.read({stopId:stop.id,signal})
    if(signal.aborted)return offline.read()
    return normalize(raw,stop)
  } catch {return offline.read()}
}
const epoch=v=>Number.isSafeInteger(v)&&v>0&&v<8640000000000000
export function normalize(data,stop){
  if(!data || data.synthetic!==true || data.kind==='unavailable')return offline.read()
  if(data.stopId!==stop.id)return {kind:'unmatched'}
  if(!epoch(data.asOf))return offline.read()
  if(data.kind==='no-service')return {kind:'no-service'}
  if(!Array.isArray(data.rows))return offline.read()
  if(!data.rows.length)return {kind:'empty'}
  const rows=[], seen=new Set()
  let unmatched=0,stale=0,invalid=0
  for(const r of data.rows){
    if(!r||r.stopId!==stop.id||!stop.routes.some(n=>routeKey(n)===r.routeId)){
      unmatched++;continue
    }
    if(r.cancelled||r.skipped)continue
    const age=epoch(r.observedAt)?(data.asOf-r.observedAt)/1000:null
    const scheduled=epoch(r.scheduled)&&r.scheduled>=data.asOf?r.scheduled:null
    const expired=age!==null&&age>90
    const valid=age!==null&&age>=0&&!expired&&epoch(r.predicted)&&r.predicted>=data.asOf
    if(expired)stale++
    else if(r.predicted!=null&&!valid)invalid++
    if(!scheduled&&!valid)continue
    const key=[r.routeId,scheduled,valid?r.predicted:null].join('|')
    if(seen.has(key))continue
    seen.add(key)
    rows.push({routeId:r.routeId,toward:typeof r.toward==='string'?r.toward.slice(0,64):'Sample route',
      scheduled,predicted:valid?r.predicted:null,age:valid||expired?Math.floor(age):null,stale:expired})
  }
  rows.sort((a,b)=>(a.predicted??a.scheduled)-(b.predicted??b.scheduled))
  return {kind:rows.length?'sample':stale?'stale':unmatched?'unmatched':invalid?'unavailable':'empty',rows,unmatched,stale,invalid}
}

// Inert handoff sketch only. The caller supplies the trusted public destination registry.
// Build from validated identifiers. Never pass the shared state or user records through.
export function plannerDraft(state,catalog){
  const stop=stopFor(state.stopId,state.campus)
  if(!stop?.platformId||!Array.isArray(catalog)||typeof state.buildingId!=='string'||!/^\d{4}[A-Z]?$/.test(state.buildingId))return null
  if(!catalog.some(row=>row.id===state.buildingId&&row.campus===state.campus))return null
  return {destinationId:state.buildingId,stopId:stop.id}
}
