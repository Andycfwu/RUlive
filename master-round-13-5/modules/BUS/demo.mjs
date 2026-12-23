// Entirely invented test clock. Never sampled from a transit service.
const asOf=Date.UTC(2032,0,15,17,0)
export function fixture(scenario='normal'){
  return {synthetic:true,read({stopId}){
    const data={synthetic:true,stopId,asOf,rows:[]}
    if(scenario==='failure')throw Error('Offline test')
    if(scenario==='empty')return data
    if(scenario==='no-service')return {...data,kind:'no-service'}
    if(scenario==='unmatched')return {...data,stopId:'unmatched'}
    if(stopId!=='livingston-plaza')return data
    const row=(routeId,toward,min,prediction,seconds)=>({
      stopId,routeId,toward,scheduled:asOf+min*60000,
      predicted:prediction==null?null:asOf+prediction*60000,
      observedAt:seconds==null?null:asOf-seconds*1000})
    data.rows=scenario==='stale'?[row('LX','College Avenue',14,16,155)]:
      [row('LX','College Avenue',14,16,24),row('B','Busch',19)]
    return data
  }}
}
export const demoAdapter=fixture()
