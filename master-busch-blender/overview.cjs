const {chromium}=require('../master-round-5/node_modules/playwright-core'),m=require('./out/manifest.json'),assert=require('assert')
;(async()=>{
const b=await chromium.launch({executablePath:process.env.HOME+'/Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell',args:['--use-angle=metal','--enable-unsafe-swiftshader']})
try{
const proof=require('./validation.json'),walk=require('./walk.json'),checks=require('./checks.json')
assert(!checks.errors.length)
for(const s of checks.result){
 assert.equal(s.hash,proof.hash);assert.equal(s.errors.length,0)
 assert.equal(s.lod,2)
}
assert.equal(walk.hash,proof.hash)
assert.equal(new Set(walk.switches.map(s=>s[0])).size,5)
assert(walk.switches.every(s=>s[2]===proof.hash&&!s[3].length))
assert(!walk.s.stop&&!walk.w.stop&&walk.s.pos[1]>walk.w.pos[1]+.5)
for(let i=1;i<walk.steps.length;i++)assert(Math.abs(walk.steps[i][1].H-walk.steps[i-1][1].H)<.14)
const rows=[]
for(let mobile of [false,true]){
 let p=await b.newPage({viewport:mobile?{width:390,height:844}:{width:1260,height:810},hasTouch:mobile,isMobile:mobile})
 await p.goto('http://127.0.0.1:4313/?campus=busch&building=3834&view=plan')
 await p.waitForFunction(()=>window.RUN&&!RUN.snapshot().busy&&RUN.snapshot().readyAt!=null)
 await p.waitForTimeout(380)
 let s=await p.evaluate(()=>RUN.snapshot())
 let lod=new Map(s.drawn).get('building:3834')
 assert.equal(lod,0);assert.equal(s.hash,proof.hash);assert(!s.errors.length)
 rows.push({hash:s.hash,mobile,tri:s.triangles,calls:s.calls,lod})
 await p.screenshot({path:'previews/plan-'+mobile+'.jpg'})
 await p.close()
}
console.log(rows)
require('fs').writeFileSync('overhead.json',JSON.stringify(rows,null,2))
}finally{await b.close()}
})()
