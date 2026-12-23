const {chromium}=require('../master-round-5/node_modules/playwright-core'),m=require('./out/manifest.json'),assert=require('assert')
;(async()=>{
const b=await chromium.launch({executablePath:process.env.HOME+'/Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell',args:['--use-angle=metal','--enable-unsafe-swiftshader']})
try{
let result=[],errors=[]
for(const kind of process.argv.slice(2)){
 const mobile=kind==='mobile',shot=mobile?1:Number(kind)
 const p=await b.newPage({viewport:mobile?{width:390,height:844}:{width:1360,height:870},deviceScaleFactor:mobile?1.5:1})
 p.on('console',v=>{if(['warning','error'].includes(v.type()))console.log(v.text().slice(0,355))});p.on('pageerror',e=>{errors.push(e.message);console.log(e.message)})
 const url='http://127.0.0.1:4313/?campus=busch&building=3834&view='+([0,5].includes(shot)?'orbit':'eye')+'&shot='+shot
 await p.goto(url)
 const ready=async()=>{await p.waitForFunction(()=>window.RUN&&!RUN.snapshot().busy&&RUN.snapshot().readyAt!=null,null,{timeout:8500});await p.waitForTimeout(370)}
 await ready()
 async function record(key){
 const s=await p.evaluate(()=>({...RUN.snapshot(),wire:performance.getEntriesByType('resource').reduce((s,r)=>s+r.transferSize,0)}))
 const row={key,hash:s.hash,url:p.url(),mode:s.mode,wire:s.wire,ms:s.readyAt,calls:s.calls,tri:s.triangles,lod:new Map(s.drawn).get('building:3834'),errors:s.errors,blocked:s.blocked,position:s.position}
 result.push(row);console.log(key,s.mode,s.wire,s.calls,s.triangles,row.lod,s.errors,s.blocked,s.position)
 assert.equal(s.version,m.version)
 await p.screenshot({path:'previews/'+key+'.jpg',quality:94})
 }
 await record(kind)
 if(([0,1,2,17,18,15].includes(shot))&&!mobile){
 await p.click('#compare');await ready();await record(shot===1?'before':shot===0?'baseline-frontage':'before-'+shot)
 await p.keyboard.press('b');await ready();await record(shot===1?'after':shot===0?'pilot-frontage':'after-'+shot)
 if(shot===1){
 await p.keyboard.down('w');await p.waitForTimeout(3700);await p.keyboard.up('w');await record('walk')}
 }
 await p.close()
}
require('fs').writeFileSync('checks.json',JSON.stringify({result,errors},null,2))
}finally{await b.close()}
})()
