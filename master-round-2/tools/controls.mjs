import assert from 'node:assert/strict';
import {chromium} from 'playwright-core';
import {pathToFileURL,fileURLToPath} from 'node:url';
import {readFileSync,writeFileSync as write} from 'node:fs';
import {createHash} from 'node:crypto';
process.chdir(fileURLToPath(new URL('..',import.meta.url)));
const results=process.argv[2]?JSON.parse(readFileSync("assets/controls.json")):{};
for(const [kind,viewport] of Object.entries({desktop:{width:1280,height:800},portrait:{width:390,height:844}})){
 if(process.argv[2]&&kind!==process.argv[2])continue;
 const browser=await chromium.launch({executablePath:process.env.CHROMIUM,channel:process.env.CHROMIUM?undefined:'chrome',args:['--enable-unsafe-swiftshader','--use-angle=swiftshader']});
try {

  const page=await browser.newPage({viewport,offline:true,reducedMotion:'reduce'});
  const errors=[];
  page.on('crash',()=>console.error('Chrome page crashed'));
  page.on('pageerror',e=>errors.push(e.message));
  page.on('console',e=>{if(e.type()==='error')errors.push(e.text().slice(0,160))});
  await page.goto(pathToFileURL('RuLive.html').href);
  const wait=k=>page.waitForSelector('canvas[data-camera="'+k+'"]',{timeout:60000});
  await wait('Campus');
  // Only hash the canvas area between the header and thumbnail strip with the panel closed.
  const snapshot=async()=>{
   await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
   const shot=await page.screenshot({clip:{x:0,y:92,width:viewport.width,height:viewport.height-222}});
   return createHash('sha256').update(shot).digest('hex');
  };
  results[kind]={viewport,errors};
  for(const [id,cam] of Object.entries({A:'Tower',B:'Corner',C:'FrontC',glass:'Apron',LSC:'Center',finishes:'Corner',reflections:'Brick'})){
   await page.locator('[data-key="'+cam+'"]').click();await wait(cam);
   const start=await snapshot(),series=[];
   for(let j=0;j<2;j++){
    await page.click('#layers');await page.locator('#'+id).click();await page.click('#layers');
    series.push(await snapshot());
   }
   results[kind][id]={cam,changed:start!==series[0],restored:start===series[1]};
   console.log(kind,id,results[kind][id]);
  }
  assert.deepEqual(errors,[]);
  for(const record of Object.values(results[kind]).filter(r=>r.cam))assert(record.changed&&record.restored);
  await page.close();
  write('assets/controls.json',JSON.stringify(results,null,2)+'\n');
 }finally{await browser.close()}
}
