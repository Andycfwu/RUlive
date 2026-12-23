const {chromium}=require('../master-round-5/node_modules/playwright-core'),m=require('./out/manifest.json'),assert=require('assert')
;(async()=>{
const b=await chromium.launch({executablePath:process.env.HOME+'/Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell',args:['--use-angle=metal','--enable-unsafe-swiftshader']})
try{
const p=await b.newPage({viewport:{width:390,height:844},deviceScaleFactor:1.5,hasTouch:true,isMobile:true})
const errors=[]
p.on('pageerror',e=>errors.push(e.message))
await p.goto('http://127.0.0.1:4313/?campus=busch&building=3834&view=eye&shot=2')
let rows=[]
for(let i=0;i<3;i++){
 if(i)await p.locator('#compare').tap()
 await p.waitForFunction(()=>window.RUN&&!RUN.snapshot().busy&&RUN.snapshot().readyAt!==null)
 await p.waitForTimeout(350)
 let s=await p.evaluate(()=>RUN.snapshot())
 rows.push([s.hash,await p.textContent('#tag'),s.triangles,s.position,s.errors])
}
assert.deepEqual(errors,[]);assert.deepEqual(rows[0],rows[2]);assert.deepEqual(rows[0][3],rows[1][3]);assert.notEqual(rows[0][1],rows[1][1])
console.log(rows);require('fs').writeFileSync('touch.json',JSON.stringify(rows))
}finally{await b.close()}
})()
