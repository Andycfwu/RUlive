import {halls} from './halls.mjs'
export const meals=['breakfast','lunch','dinner']
const validHall=id=>halls.some(h=>h.id===id)
export function paths(id){
  return validHall(id)?{menu:'/hall/'+id,plate:'/plate'}:null
}
export function links(id,host){
  const p=paths(id)
  if(!p||typeof host!=='string'||!/^https?:\/\/[^/?#@\s\\]+\/?$/i.test(host))return null
  try{
    const url=new URL(host)
    if(url.protocol!=='https:'&&url.hostname!=='127.0.0.1'&&url.hostname!=='localhost')return null
    return {menu:url.origin+p.menu,plate:url.origin+p.plate}
  }catch{return null}
}
// Scope every record to one service date, provider ID and explicit meal.
// No nutrition defaults and no conversion of missing data into no service.
export function normalize(record,id,meal,date){
  const absent={status:'unavailable',date:null,items:[]}
  if(!validHall(id)||!meals.includes(meal)||!/^\d{4}-\d\d-\d\d$/.test(date)||!Number.isFinite(Date.parse(date))||
    new Date(date).toISOString().slice(0,10)!==date||record?.hallId!==id||record.meal!==meal||record.date!==date||!Array.isArray(record.items))return absent
  if(record.status==='no-service'&&!record.items.length)return {...absent,status:'no-service',date}
  if(!['partial','highlights'].includes(record.status))return absent
  const clean=v=>typeof v==='string'?v.trim():''
  const items=record.items.filter(v=>clean(v?.name)).map(v=>({name:clean(v.name),station:clean(v.station)||null}))
  if(!items.length)return record.status==='partial'?{...absent,date,status:'partial'}:absent
  return {status:items.length!==record.items.length?'partial':record.status,date,items:items.slice(0,2)}
}
const day='2026-09-08'
const sample={
  livingston:[['Roasted tomato pasta','Pasta counter'],['Sesame rice bowl','Grain bowls']],
  busch:[['Baked ziti','Pasta counter'],['Cucumber salad','Salad bar']],
  neilson:[['Garden flatbread','Bakery'],['Squash soup','Soup counter']],
  atrium:[['Roasted vegetable wrap','Deli'],['Citrus salad','Salad bar']]
}
export function mealFor(id,meal,demo){
  if(demo!==true||!validHall(id)||!meals.includes(meal))return normalize(null,id,meal,day)
  const status={breakfast:'no-service',lunch:'highlights',dinner:'partial'}[meal]
  const items=meal==='breakfast'?[]:meal==='dinner'?[{name:'Herb potatoes',station:'Kitchen'}]:sample[id].map(([name,station])=>({name,station}))
  return normalize({hallId:id,meal,date:day,items,status},id,meal,day)
}
export function destination(h,campus){
  return {service:'dining',buildingId:h.buildingId,hallId:h.id,campus:h.campus|| (h.campusOptions.includes(campus)?campus:null),stopId:null,routeId:null,shot:null}
}
export function selected(s){
  if(s.hallId!=null)return halls.find(h=>h.id===s.hallId&&(!s.buildingId||s.buildingId===h.buildingId))
  const matches=halls.filter(h=>h.buildingId===s.buildingId)
  return matches.length===1?matches[0]:undefined
}
const located=r=>r&&Number.isFinite(r.lon)&&Number.isFinite(r.lat)&&Math.abs(r.lat)<=90&&Math.abs(r.lon)<=180
export function nearby(h,stops){
  if(!located(h)||!Array.isArray(stops))return null
  // Short local WGS84 chord approximation for ranking only. No walking estimate.
  const range=s=>111195*Math.hypot(s.lat-h.lat,(s.lon-h.lon)*Math.cos(h.lat*Math.PI/180))
  const eligible=stops.filter(s=>located(s)&&s.campus===h.campus&&typeof s.id==='string'&&s.id.trim()&&
    typeof s.name==='string'&&s.name.trim()&&s.source&&(s.confidence==='verified'||(s.confidence==='inferred'&&s.providerId&&s.platformId))&&range(s)<=650)
  if(h.id==='livingston'){
    const plaza=eligible.find(s=>/livingston plaza/i.test(s.name))
    if(plaza)return plaza
  }
  return eligible.sort((a,b)=>range(a)-range(b))[0]??null
}
