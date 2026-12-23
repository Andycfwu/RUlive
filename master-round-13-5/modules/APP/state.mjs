import {touchOnly} from './device.mjs'
import {views} from './reviewed.mjs'
import {titles,IDs,campuses} from './lookup.mjs'
export const known=id=>Object.hasOwn(IDs,id)
export const centers={livingston:'4160',busch:'3834','college-avenue':'3133',cook:'6290',douglass:'8320'}
export const labels={livingston:'Livingston',busch:'Busch','college-avenue':'College Avenue',cook:'Cook',douglass:'Douglass'}
export const defaults={campus:'livingston',service:'explore',mode:'map',buildingId:'4160',hallId:null,stopId:null,routeId:null,shot:null,saved:[],demo:false}
const valid=(v,choices)=>choices.includes(v)
export const token=v=>typeof v==='string'&&/^[A-Za-z0-9_.:@/-]{1,100}$/.test(v)
export function reduce(s,p,records){
 const next={...s}
 if(Object.hasOwn(centers,p.campus))next.campus=p.campus
 if(valid(p.mode,['map','3d','walk']))next.mode=p.mode
 if(valid(p.service,['explore','dining','transit']))next.service=p.service
 if(typeof p.demo==='boolean')next.demo=p.demo
 const campusChanged=next.campus!==s.campus
 if(token(p.buildingId)&&(known(p.buildingId)||Object.hasOwn(titles,p.buildingId))){
  next.buildingId=p.buildingId
  const campus=known(next.buildingId)?campuses[IDs[next.buildingId][0]]:'livingston'
  if(Object.hasOwn(centers,campus))next.campus=campus
 }else if(campusChanged)next.buildingId=centers[next.campus]
 if(next.buildingId!==s.buildingId||s.campus!==next.campus)Object.assign(next,{hallId:null,stopId:null,routeId:null,shot:null})
 if(next.service!=='transit'||(Object.hasOwn(p,'stopId')&&p.stopId!==s.stopId))next.routeId=null
 if(next.service!=='transit')next.stopId=null
 for(const k of ['hallId','stopId','routeId'])if(p[k]===null||token(p[k]))next[k]=p[k]
 if(p.shot===null||(Number.isInteger(p.shot)&&p.shot>=0&&titles[next.buildingId]?.[p.shot]!=null))next.shot=p.shot
 if(next.mode==='walk'&&high(next.buildingId,next.shot))next.shot=null
 if(touchOnly&&next.mode==='walk'){
  next.mode=IDs[next.buildingId]?.[1]===0?'map':'3d'
  next.shot=null
 }
 const options=views[next.buildingId]
 if(next.mode==='walk'&&options&&next.shot!=null&&!options.some(v=>v.shot===next.shot)&&new URLSearchParams(location.search).get('review')!=='1')next.shot=options[0].shot
 return next
}
export function high(id,i){return i===0||i===({3834:5,3133:9,6290:9,4160:26})[id]}
export function readLink(){
 const q=new URLSearchParams(location.search),p={}
 for(const [key,k] of Object.entries({campus:'campus',service:'service',mode:'mode',building:'buildingId',hall:'hallId',stop:'stopId',route:'routeId'})){
  if(q.has(key)||q.has(k))p[k]=q.get(key)??q.get(k)
 }
 if(!p.mode&&q.has('view'))p.mode=({eye:'walk',orbit:'3d',walk:'walk',plan:'map',map:'map','3d':'3d',search:'map'})[q.get('view')]
 if(q.has('demo'))p.demo=q.get('demo')==='1'
 if(q.has('shot')||q.has('angle'))p.shot=Number(q.get('shot')??q.get('angle'))
 if(!p.mode&&p.buildingId&&p.shot!=null)p.mode=high(p.buildingId,p.shot)?'3d':'walk'
 if(p.campus&&!p.buildingId)p.buildingId=centers[p.campus]
 if(p.buildingId&&!known(p.buildingId)&&!Object.hasOwn(titles,p.buildingId))p.buildingId=centers[p.campus]||'4160'
 return p
}
export function address(s){
 const u=new URL(location.href),q=u.searchParams
 for(const k of ['view','angle','buildingId','hallId','stopId','routeId'])q.delete(k)
 for(const [k,v] of Object.entries({campus:s.campus,building:s.buildingId,mode:s.mode,service:s.service,shot:s.shot,hall:s.hallId,stop:s.stopId,route:s.routeId,demo:s.demo?1:null})){
  if(v==null)q.delete(k);else q.set(k,v)
 }
 if(q.get('review')!=='1'){q.delete('study');q.delete('baseline')}
 return u
}
