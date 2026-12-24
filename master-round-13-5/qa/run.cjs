const {fs,url,get,hash,m,base,build,write,routes,faults,launch,page}=require('./common.cjs')
const names=['APP','REG','BUS','FOOD','WAY','MAP']
const path='proof/'+build+(process.argv[2]==='targeted'?'-targeted':'')
fs.mkdirSync(path,{recursive:true})
const result={build,baseline:base,at:new Date(),names,cases:[],sessions:[],faults}
function save(){write(path+'/results.json',result)}
function check(group,test,ok,detail,owner='QA',severity='P1',evidence='results.json'){
 result.cases.push({group,test,status:ok==null?'pending':ok?'pass':'fail',detail:String(detail),owner,severity,evidence,build})
}
function addRow(r,test,ok,note,owner='APP',sev='P1',evidence){check(r.name,test,ok,note,owner,sev,evidence)}
async function session(b,name,w,fn,opts={}){
 const {p,ctx,net,denied,errors,cdp}=await page(b,w,{reducedMotion:'reduce'})
 const r={name,w,net,denied,errors,events:[]}
 result.sessions.push(r)
 const open=async(q='')=>{await p.goto(url+'/'+q,{waitUntil:'domcontentloaded'});await p.waitForFunction(()=>window.QA?.ready);r.issues=await p.evaluate(()=>QA.issues);if(r.issues.length)throw Error(r.issues.join(' '))}
 try{await fn({p,r,ctx,open,cdp,addRow,path})}catch(e){r.exception=e.message.slice(0,500);await p.screenshot({path:path+'/'+name+'-error.jpg',quality:80,timeout:2000}).catch(()=>{})
 addRow(r,'Complete sequence',false,r.exception,'QA','P1',name+'-error.jpg');console.log(name,r.exception)}
 finally{
  await ctx.close()
  const mismatches=net.filter(a=>a.status===200&&!a.cache&&(a.sha!==routes.get(a.path)?.h||a.version!==build))
  addRow(r,'Response digests',!mismatches.length&&net.some(a=>a.sha),mismatches.length?JSON.stringify(mismatches.slice(0,2)):'Compare noncached success headers to in-memory allowlist. Server hashes actual bytes.','QA','P0')
  addRow(r,'Loopback isolation',!denied.length,denied.join(', ')||'No remote URL requested','APP','P0')
  if(!opts.degraded)addRow(r,'Console and responses',!errors.length&&!net.some(q=>q.status>=400),JSON.stringify([errors.slice(0,2),net.filter(q=>q.status>=400).slice(0,3)]))
  save();console.log(name,net.length,'requests',result.cases.filter(a=>a.group===name&&a.status==='fail').length,'failed')
 }
}
async function contracts({p,r,open}){
 await open('?contract=1')
 const info=r.contracts=await p.evaluate(async()=>{
  const {modules,assets}=QA,rows=await (await fetch(assets.catalog)).json(),rt=await (await fetch(assets.runtime)).json()
  const base={campus:'livingston',buildingId:'4160',hallId:null,stopId:null,routeId:null,service:'explore',mode:'map',shot:null,saved:[],demo:false}
  const o={controllers:[],joins:{},search:{},views:{}}
  for(const id of Object.keys(modules).sort()){
   const mod=modules[id]
   if(id==='APP')continue
   for(const slot of id==='REG'?['search','place']:[{MAP:'map',WAY:'way',BUS:'bus',FOOD:'food'}[id]]){
    const host=document.createElement('div');host.style.cssText='position:relative;width:390px;height:480px';document.body.append(host)
    let s={...base,...(id==='BUS'?{service:'transit'}:id==='FOOD'?{service:'dining',buildingId:'4176'}:id==='WAY'?{mode:'walk',shot:2}:{})}
    const rec={id,slot};o.controllers.push(rec)
    try{const c=mod.mount(host,{slot,modules,assets,dispatch:()=>{},getState:()=>s})
     rec.sync=typeof c?.update==='function'&&typeof c.destroy==='function';c.update(s);await new Promise(f=>setTimeout(f,180));rec.preview=host.innerText.slice(0,260)
     c.destroy();rec.children=host.childElementCount
    }catch(e){rec.error=e.message}finally{host.remove()}
   }
  }
  if(modules.REG){
   const find=(q,c='livingston')=>modules.REG.search(rows,q,c).map(t=>t.id)
   for(const q of ['LSC','4160','Livi','Carr','4176','3834','3133','6290','8320','3022','CAC','University Housing Storage Shed','84 Joyce Kilmer Avenue','zz_no_such_place'])o.search[q]=find(q).slice(0,20)
   for(const c of ['cook','douglass'])o.search[c]=find('University Housing Storage Shed',c)
   let start=performance.now();o.unranked=rows.filter(t=>find(t.id,t.campus)[0]!==t.id).map(t=>t.id);o.exhaustiveMs=performance.now()-start
   const times=[];for(let j=0;j<120;j++){const t=performance.now();find(['LSC','Carr','4176','Livi','Cook','College Avenue'][j%6]);times.push(performance.now()-t)}
   times.sort((a,b)=>a-b);o.latency={p50:times[60],p95:times[113],max:times.at(-1)}
  }
  for(const [key,id] of [['halls','FOOD'],['stops','BUS']])if(modules[id]){
   const a=modules[id][key],bad=[]
   for(const t of a)if(!['id','name','campus','buildingId','lon','lat','confidence','source'].every(k=>k in t)||!t.source||typeof t.id!=='string'||t.buildingId!=null&&!rows.some(v=>v.id===t.buildingId&&v.campus===t.campus)||t.lon!=null&&!(t.lon< -74&&t.lon> -75&&t.lat>40&&t.lat<41))bad.push(t.id)
   o.joins[key]={count:a.length,unique:new Set(a.map(t=>t.id)).size,bad,matched:a.find(t=>key==='halls'?t.buildingId==='4176':/livingston plaza/i.test(t.name))}
  }
  if(modules.WAY)for(const id of ['4160','4176','3133','3834','6290','8320','3022']){
   const v=modules.WAY.viewpoints(rt,id);o.views[id]={count:v.length,valid:v.every(t=>Number.isInteger(t.shot)&&!!rt.places[id]?.views[t.shot]&&t.label),labels:v.map(t=>t.label)}
  }
  return o
 })
 for(const c of info.controllers)addRow(r,c.id+' '+c.slot+' controller',c.sync&&!c.error,JSON.stringify(c),c.id)
 if(names.includes('REG')){
  for(const [q,id] of Object.entries({LSC:'4160',Livi:'4160',Carr:'4147',4176:'4176',4160:'4160',3834:'3834',3133:'3133',6290:'6290',8320:'8320',3022:'3022'}))addRow(r,'Rank '+q,info.search[q][0]===id,'Top '+info.search[q][0]+' expected '+id,'REG')
  addRow(r,'All exact IDs',info.unranked.length===0,info.unranked.length+' missed of 738, including held IDs','REG')
  addRow(r,'Ambiguous shed', ['6327','6419','8338'].every(id=>info.search['University Housing Storage Shed'].includes(id))&&['6327','6419'].includes(info.search.cook[0])&&info.search.douglass[0]==='8338',JSON.stringify([info.search.cook,info.search.douglass]),'REG')
  addRow(r,'Cached ranking p95',info.latency.p95<=100,JSON.stringify(info.latency)+' ms, 120 calls','REG')
 }
 for(const [k,v] of Object.entries(info.joins))addRow(r,k+' joins',v.count===v.unique&&!v.bad.length&&!!v.matched,JSON.stringify(v),k==='halls'?'FOOD':'BUS')
 for(const [i,v] of Object.entries(info.views))addRow(r,i+' camera index',v.valid&&(i==='3022'?v.count===0:i==='4160'?v.labels.some(t=>/Joyce/i.test(t)):true),JSON.stringify(v),'WAY')
}
launch(async b=>{
 result.browser=b.version()
 if(process.argv[2]!=='targeted')await session(b,'Standalone',390,contracts)
 await require('./tests.cjs')({b,session,check,names,result,save,path})
 result.ended=new Date()
 if(hash(get('proof/master.json')).slice(0,12)!==build)throw Error('build drift')
 save()
 for(const row of result.cases)if(row.status!=='pass')console.log(row.group,row.test,row.status,row.detail.slice(0,180))
}).catch(e=>{console.error(e);process.exitCode=1})
