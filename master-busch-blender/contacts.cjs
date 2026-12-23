const {chromium}=require('../master-round-5/node_modules/playwright-core'),m=require('./out/manifest.json'),assert=require('assert')
;(async()=>{
const b=await chromium.launch({executablePath:process.env.HOME+'/Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell',args:['--use-angle=metal','--enable-unsafe-swiftshader']})
try{
const p=await b.newPage({viewport:{width:1160,height:810}})
p.on('pageerror',console.log)
const ready=async()=>{await p.waitForFunction(()=>window.RUN&&!RUN.snapshot().busy&&RUN.snapshot().readyAt!=null);await p.waitForTimeout(320)}
await p.goto('http://127.0.0.1:4313/?campus=busch&building=3834&view=eye&shot=6')
await ready()
const test=await p.evaluate(()=>{
 const probe=(x,y)=>RUN.probe(153558.477-x*.39+y*.920815,187628.528+.920815*x+.39*y)
 const checks={}
 for(const [key,x,y,a,d] of [['68',35.855,-73.56,1,0],['59',-17.206,-71.658,-.68,-.73],['south',29.453,-124.579,.33,-.94],['main',4.43,-10.62,0,1],['court',-15.66,-16.19,0,1],['highGlass',-8.1,-21.61,0,1]]){
  checks[key]=[0,.65,1,1.5,2,3].map(t=>probe(x+t*a,y+t*d))
 }
 const loop=Array.from({length:85},(_,j)=>probe(4.8,-4+j*.25))
 return {hash:RUN.snapshot().hash,checks,loop}
})
console.log(test.hash)
for(const [id,probes]of Object.entries(test.checks))console.log(id,probes.map(t=>t?t.H.toFixed(3)+' '+(t.hit||'ok'):'n/a').join(','))
console.log(test.loop.filter(t=>t?.hit||!t).length,'blocked',Math.max(...test.loop.slice(1).map((t,i)=>Math.abs(t.H-test.loop[i].H))))
require('fs').writeFileSync('contacts.json',JSON.stringify(test,null,2))
}finally{await b.close()}
})()
