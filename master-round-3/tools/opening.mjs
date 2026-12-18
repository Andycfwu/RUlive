// Open the photo-matched angle via the actual review page (local file only).
import {chromium} from 'playwright-core';
import {pathToFileURL} from 'node:url';
import {writeFileSync as write} from 'node:fs';
import assert from 'node:assert/strict';
const browser=await chromium.launch({executablePath:process.env.CHROMIUM,channel:process.env.CHROMIUM?undefined:'chrome',args:['--enable-unsafe-swiftshader','--use-angle=swiftshader']});
try{
 const page=await browser.newPage({viewport:{width:1260,height:788},offline:true,reducedMotion:'reduce'});
 const errors=[],keys={v:'LinkB',u:'ParkingB',i:'InnerB',o:'OuterB',h:'Market',g:'GardenC'};
 page.on('pageerror',e=>errors.push(e.message));
 await page.goto(pathToFileURL('audit/index.html').href+'#B-Axis');
 assert.equal(await page.locator('select').inputValue(),'B-Axis');
 await page.locator('#entry a[href$="#LinkB"]').click();
 for(const [key,view] of Object.entries(keys)){
    if(view!=='LinkB')await page.keyboard.press(key);
    await page.waitForSelector('canvas[data-camera="'+view+'"]',{timeout:60000});
    assert.equal(await page.locator('nav button[aria-pressed="true"]').getAttribute('data-key'),view);
 }
 assert.deepEqual(errors,[]);
 write('audit/shortcuts.json',JSON.stringify({keys,errors},null,2)+'\n');
}finally{await browser.close()}
