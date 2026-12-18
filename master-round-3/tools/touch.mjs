import {chromium} from 'playwright-core';
import {pathToFileURL} from 'node:url';
import {writeFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const browser=await chromium.launch({executablePath:process.env.CHROMIUM,channel:process.env.CHROMIUM?undefined:'chrome',args:['--enable-unsafe-swiftshader','--use-angle=swiftshader']});
try{
 const viewport={width:390,height:844};
 const page=await browser.newPage({viewport,deviceScaleFactor:2,isMobile:true,hasTouch:true,offline:true,reducedMotion:'no-preference'});
 const errors=[];
 page.on('pageerror',e=>errors.push(e.message));
 page.on('console',m=>{if(m.type()==='error')errors.push(m.text().slice(0,120))});
 await page.goto(pathToFileURL('RuLive.html').href);
 const wait=key=>page.waitForSelector('#scene[data-camera="'+key+'"]',{timeout:60000});
 await wait('Campus');
 const canvas=page.locator('#scene');
 const size=()=>canvas.evaluate(c=>c.width);
 const full=await size();
 const client=await page.context().newCDPSession(page);
 const drag=(type,x)=>client.send('Input.dispatchTouchEvent',{type,touchPoints:x?[{id:1,x,y:420}]:[]});
 const pose=()=>page.locator('#needle').evaluate(n=>n.style.transform);
 const before=await pose();
 await drag('touchStart',110);
 for(let i=1;i<=8;i++)await drag('touchMove',110+i*16);
 await page.waitForFunction(w=>document.querySelector('#scene').width<w,full);
 const moving=await size();
 await drag('touchEnd');
 await page.waitForFunction(w=>document.querySelector('#scene').width===w,full);
 const after=await pose();
 assert.notEqual(before,after);
 const tour=['Tower','Corner','ParkingB','InnerB','LinkB','FrontC','Center','Entrance','Campus'];
 for(const key of tour){
  await page.locator('[data-key="'+key+'"]').tap();
  await wait(key);
  assert.equal(await size(),full);
 }
 const result={viewport,deviceScaleFactor:2,full,moving,before,after,tour,errors};
 assert.deepEqual(errors,[]);
 console.log(result);
 writeFileSync('assets/touch.json',JSON.stringify(result,null,2)+'\n');
}finally{await browser.close()}
