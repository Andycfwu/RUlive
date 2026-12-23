// Like the prepared REG index, rows and IDs survive ranking unchanged.
const index = new WeakMap()
export const campuses = {livingston:'Livingston',busch:'Busch','college-avenue':'College Avenue',cook:'Cook',douglass:'Douglass'}
const districts={CD:'Cook / Douglass',NB:'New Brunswick',RBHS:'RBHS'}
const hubs={livingston:'4160',busch:'3834','college-avenue':'3133',cook:'6290',douglass:'8320'}
const codes={'cook douglass':'CD','c d':'CD',liv:'livingston',livi:'livingston',livingston:'livingston',bu:'busch',busch:'busch',cac:'college-avenue',ca:'college-avenue','college ave':'college-avenue',cook:'cook',douglass:'douglass',cd:'CD',dc:'douglass'}
export const area = r => campuses[r.campus] || districts[r.district] || 'Campus unassigned'
export const norm = s => String(s??'').toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f’']/g,'').replace(/&/g,' and ').replace(/[^a-z0-9]+/g,' ').trim().replace(/\b(avenue|street|road|boulevard|drive|lane|place|parkway)\b/g,w=>({avenue:'ave',street:'st',road:'rd',boulevard:'blvd',drive:'dr',lane:'ln',place:'pl',parkway:'pkwy'})[w])
function make(rows){
 const ids=new Map()
 const list=rows.map(r=>{
  if(!r||typeof r.id!=='string'||!r.id||ids.has(r.id)||typeof r.name!=='string'||!r.name||!Array.isArray(r.aliases)||r.aliases.some(a=>typeof a!=='string')||(r.address!=null&&typeof r.address!=='string'))throw Error('Invalid catalog')
  ids.set(r.id,r)
  const n=norm(r.name),a=r.aliases.map(norm),d=norm(r.address)
  const keys=[n,...a,d],words=keys.join(' ').split(' ')
  return {r,n,a,d,keys,words}
 })
 const entry={list,ids};index.set(rows,entry);return entry
}
export function catalog(rows){return index.get(rows)??make(rows)}
const inArea=(r,key)=>r.campus===key||r.district===key
export function search(records,query,campus){
 const raw=String(query??'').trim().replace(/^#\s*/,'')
 if(!raw||!Array.isArray(records))return []
 const {list,ids}=catalog(records)
 if(ids.has(raw))return [ids.get(raw)]
 const term=norm(raw)
 if(!term)return []
 const words=term.split(' '),ranked=[]
 let region=null,rest=term
 for(const [k,v] of Object.entries(codes)){
  if(term===k||term.startsWith(k+' ')){region=v;rest=term.slice(k.length).trim();break}
  if(term.endsWith(' '+k)){region=v;rest=term.slice(0,-k.length).trim();break}
 }
 const other=rest.split(' '),number=/^\d+(\.\d*)?$/.test(raw)
 for(const {r,n,a,d,keys,words:tokens} of list){
  let score
  if(n===term)score=0
  else if(a.includes(term))score=1
  else if(d===term)score=2
  else if(region&&!rest&&inArea(r,region))score=hubs[r.campus]===r.id?3:4
  else if(region&&!rest)continue
  else if(region&&rest&&inArea(r,region)&&keys.includes(rest))score=5
  else if(number&&r.id.startsWith(raw))score=6
  else if(keys.some(k=>(' '+k+' ').includes(' '+term+' ')))score=6.5
  else if(n.startsWith(term))score=7
  else if(a.some(s=>s.startsWith(term)))score=8
  else if(d.startsWith(term))score=9
  else if(n.includes(' '+term))score=10
  else if(region&&!rest)continue
  else if(region&&rest&&inArea(r,region)&&other.every(w=>tokens.some(s=>s.startsWith(w))))score=11
  else if(words.every(w=>tokens.some(s=>s.startsWith(w))))score=12
  else if(term.length>=5&&keys.some(s=>s.includes(term)))score=13
  else continue
  ranked.push({r,score,local:r.campus===campus?0:1})
 }
 return ranked.sort((a,b)=>a.score-b.score||a.local-b.local||a.r.name.localeCompare(b.r.name,'en')||a.r.id.localeCompare(b.r.id,'en')).map(x=>x.r)
}
