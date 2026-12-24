// Reuse the M2 load and motion protocol verbatim, with live delivery in place
// of the offline fixture. Keep the old results and frozen scripts read-only.
const fs=require('fs'),{build}=require('./common.cjs')
const source='../master-round-12-5/benchmark/RuLive-Mac-Test/run.cjs'
const text=fs.readFileSync(source,'utf8')
const body=text.slice(text.indexOf(' const hw='),text.indexOf(" if(fs.existsSync('report.cjs'))"))
if(!body.includes('results.median=')||!body.includes('for(let i=0;i<(capture?1:3);i++)')) throw Error('review benchmark source')
const pre=text.slice(text.indexOf('const write='),text.indexOf('const inventory='))
const runtime=`const fs=require('fs'),assert=require('node:assert/strict'),cp=require('child_process'),capture=false,build='${build}',errors=[],pending=[],url='http://127.0.0.1:4335/'
${pre}
const round=n=>Math.round(n*10)/10
;(async()=>{const b=await require('../../preview-test.cjs').launch(false)
try{
${body.replace("const dest='result-'+Date.now()+'.json'", "const dest='proof/'+build+'/benchmark-'+Date.now()+'.json'").replace('if(r.status()>=400)','if(r.status()>=400||r.url().startsWith("http")&&r.status()===200&&r.headers()["x-rulive-build"]!==build)')}
}finally{await b.close()}})().catch(e=>{console.error(e);process.exitCode=1})`
fs.mkdirSync('proof/'+build,{recursive:true})
fs.writeFileSync('proof/'+build+'/benchmark.cjs',runtime)
require('../proof/'+build+'/benchmark.cjs')
