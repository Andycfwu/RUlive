const {chromium}=require('../master-round-5/node_modules/playwright-core'),m=require('./out/manifest.json'),assert=require('assert')
;(async()=>{
const b=await chromium.launch({executablePath:process.env.HOME+'/Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell',args:['--use-angle=metal','--enable-unsafe-swiftshader']})
try{
const p=await b.newPage({viewport:{width:1160,height:810}})
p.on('pageerror',console.log)
const ready=async()=>{await p.waitForFunction(()=>window.RUN&&!RUN.snapshot().busy&&RUN.snapshot().readyAt!=null);await p.waitForTimeout(320)}
await p.goto('http://127.0.0.1:4313/?campus=busch&building=3834&view=eye&shot=6')
await ready()
const out={hash:await p.evaluate(()=>RUN.snapshot().hash),steps:[],switches:[]}
out.steps=await p.evaluate(()=>Array.from({length:37},(_,i)=>{
 let v=-7.5-i*.15,u=-14.41
 return [v,RUN.probe(153558.477-u*.39+v*.920815,187628.528+.920815*u+.39*v)]
}))
for(let [key,t] of [['w',2600],['s',2000]]){
 await p.keyboard.down(key);await p.waitForTimeout(t);await p.keyboard.up(key)
 const s=await p.evaluate(()=>RUN.snapshot())
 out[key]={pos:s.position,stop:s.blocked,errors:s.errors}
 await p.screenshot({path:'previews/stairs-'+key+'.jpg'})
 console.log(out[key])
}
for(let c of ['livingston','college-avenue','cook','douglass','busch']){
 await p.selectOption('#campus',c);await ready()
 let s=await p.evaluate(()=>RUN.snapshot())
 console.log(c,s.selected,s.errors,s.mode)
 out.switches.push([s.campus,s.selected,s.hash,s.errors,s.mode,s.triangles])
}
await p.click('#compare');await ready();await p.screenshot({path:'previews/old-frontage.jpg',quality:93})
await p.click('#compare');await ready();await p.screenshot({path:'previews/new-frontage.jpg',quality:93})
require('fs').writeFileSync('walk.json',JSON.stringify(out,null,2))
}finally{await b.close()}
})()
