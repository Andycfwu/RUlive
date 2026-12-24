const build=require('crypto').createHash('sha256').update(require('fs').readFileSync('proof/master.json')).digest('hex').slice(0,12)
const r=require('../proof/'+build+(process.argv[2]||'')+'/results.json')
console.log(r.build,r.ended,r.cases.reduce((a,v)=>(a[v.status]=(a[v.status]||0)+1,a),{}))
for(const row of r.cases)if(row.status!=='pass'||['Sustained FPS','Map startup','First neighborhood','cold Walk deep link'].includes(row.test))console.log(row.status,row.group,row.test,row.detail.slice(0,180))
