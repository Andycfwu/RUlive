import {chromium} from 'playwright-core';
import {pathToFileURL} from 'node:url';
import {writeFileSync as write,readFileSync as read} from 'node:fs';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
const viewport={width:960,height:600};
const report={viewport,software:'SwiftShader',tests:{}};
for(const [id,base] of [['round2','../master-round-2'],['round3','.']]){
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM,channel:process.env.CHROMIUM?undefined:'chrome',args:['--enable-unsafe-swiftshader','--use-angle=swiftshader']});
 const errors=[];
 try{
   const page=await browser.newPage({viewport,reducedMotion:'reduce',offline:true});
   const result=report.tests[id]={browser:browser.version(),errors};
   page.on('pageerror',e=>errors.push(e.message));
   page.on('console',m=>{if(m.type()==='error')errors.push(m.text().slice(0,120))});
   await page.addInitScript(()=>{
    window.counts={calls:0,triangles:0};
    for(const name of ['drawElements','drawArrays','drawElementsInstanced','drawArraysInstanced']){
      const proto=WebGL2RenderingContext.prototype,fn=proto[name];
      proto[name]=function(...args){
        window.counts.calls++;
        window.counts.triangles+=(name.startsWith('drawElements')?args[1]:args[2])/3;
        return fn.apply(this,args);
      };
    }
   });
   await page.goto(pathToFileURL(base+'/RuLive.html').href);
   const wait=k=>page.waitForSelector('canvas[data-camera="'+k+'"]',{timeout:60000});
   await wait('Campus');
   const hash=async()=>createHash('sha256').update(await page.screenshot({clip:{x:110,y:100,width:700,height:340}})).digest('hex');
   for(const key of ['Overview','Corner']){
     const shot=fn=>JSON.parse(read(fn+'/assets/views.json')).shots[key];
     assert.deepEqual(shot(base),shot('.'));
     await page.locator('[data-key="'+key+'"]').click();await wait(key);
     const start=await hash(),frames=[];
     await page.mouse.move(412,308);await page.mouse.down();
     const steps=key==='Corner'?24:16;
     for(let i=1;i<=steps;i++){
       const t=Date.now();
       await page.evaluate(()=>{window.counts={calls:0,triangles:0}});
       await page.mouse.move(412+i*6,308+Math.sin(i/steps*Math.PI)*19);
       const stats=await page.evaluate(async()=>{
        for(let i=0;i<4&&!window.counts.calls;i++)await new Promise(r=>requestAnimationFrame(r));
        return {...window.counts,width:document.getElementById('scene').width,contextLost:document.getElementById('scene').getContext('webgl2').isContextLost()};
       });
       frames.push({...stats,ms:Date.now()-t});
     }
     await page.mouse.up();
     await page.waitForFunction(w=>document.getElementById('scene').width===w,viewport.width);
     const end=await hash();
     const calls=frames.map(f=>f.calls);
     const mean=stat=>frames.reduce((n,f)=>n+f[stat],0)/frames.length;
     result[key]={steps,meanCalls:mean('calls'),meanInputMs:mean('ms'),restoredWidth:viewport.width,changed:start!==end,medianCalls:calls.toSorted((a,b)=>a-b)[steps/2],frames};
     console.log(id,key,start!==end,calls.join(','));
     assert(start!==end&&frames.every(f=>!f.contextLost&&f.calls>0));
     write('assets/motion.json',JSON.stringify(report,null,2)+'\n');
   }
   assert.deepEqual(errors,[]);
 }finally{await browser.close()}
}
