const {launch,url,build,fs}=require('./common.cjs')
const rows=require('../proof/repairs.json'),report=[]
launch(async b=>{
 const p=await b.newPage({viewport:{width:1440,height:860}})
 for(const id of ['4136','4137','4138','4139','4144']){
  const contacts=rows.find(r=>r.id===id).contacts
  await p.goto(url+'/?building='+id+'&mode=3d')
  await p.waitForFunction(id=>{const s=document.querySelector('iframe')?.contentWindow?.RUN?.snapshot();return s&&s.selected===id&&!s.busy&&s.readyAt!=null},id)
  const seen=new Set()
  for(const v of contacts){
   if(seen.has(v.E))continue
   seen.add(v.E)
   const hit=await p.evaluate(({E,N})=>document.querySelector('iframe').contentWindow.RUN.probe(E,N),v)
   report.push({id,...v,hit});console.log(id,v.H,hit?.H)
  }
 }
 fs.writeFileSync('proof/'+build+'/grade.json',JSON.stringify(report,null,2))
 if(report.length!==8||!report.every(v=>v.hit?.H>v.H))throw Error('inspect rendered terrain')
}).catch(e=>{console.error(e);process.exitCode=1})
