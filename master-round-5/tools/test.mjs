import {chromium} from 'playwright-core';
import {pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';
import {writeFileSync} from 'node:fs';
const mobile=process.argv.includes('mobile'),full=process.argv.includes('full');
const browser=await chromium.launch({executablePath:process.env.CHROMIUM,channel:process.env.CHROMIUM?undefined:'chrome',args:['--enable-unsafe-swiftshader','--use-angle=swiftshader']});
try{
 const page=await browser.newPage({viewport:mobile?{width:390,height:844}:{width:1280,height:800},offline:true,reducedMotion:'reduce'});
 const errors=[];
 page.on('pageerror',e=>{console.log(e);errors.push(e.message)});
 page.on('console',m=>{if(m.type()==='error'){console.log(m.text().slice(0,500));errors.push(m.text().slice(0,200))}});
 await page.goto(pathToFileURL('RuLive.html').href);
 const wait=k=>page.waitForSelector('canvas[data-camera="'+k+'"]',{timeout:60000});
 await wait('Campus');
 const shots=process.env.KEYS?process.env.KEYS.split(','):full?await page.locator('#shots button').evaluateAll(b=>b.map(x=>x.dataset.key)):['Campus','Center','Entrance','Forecourt','FrontC','Apron','WalkA','Site','Tower','CourtC','Corner'];
 for(const key of shots){
 if(key!=='Campus')await page.locator('[data-key="'+key+'"]').click();
 await wait(key);
 assert.equal(await page.locator('#shots [aria-pressed="true"]').getAttribute('data-key'),key);
 console.log(key);
 await page.screenshot({animations:'disabled',path:'previews/'+(mobile?'Mobile-':'')+key+'.png'});
 }
 console.log('Batched',await page.locator('canvas').first().getAttribute('data-batched'));
 assert.deepEqual(errors,[]);
 if(!process.argv.includes('shots')){
 await page.keyboard.press('0');await wait('Corner');
 await page.keyboard.press('r');await page.keyboard.press('m');
 await page.click('#layers');
 for(const id of ['A','B','C','LSC','street','glass','finishes','reflections']){
 const box=page.locator('#'+id);
 if(await box.isChecked())await box.uncheck();
 await box.check();
 }
 for(const mode of ['ground','mass','study']){
 await page.click('[data-mode="'+mode+'"]');
 await page.waitForSelector('canvas[data-mode="'+mode+'"]');
 }
 await page.click('#layers');
 await page.click('#layers');
 await page.locator('#gis').check();await wait('Site');
 if(await page.locator('#panel').isVisible())await page.click('#layers');
 await page.screenshot({animations:'disabled',path:'previews/'+(mobile?'Mobile-':'')+'Footprint.png'});
 const links={A:'Apron',B:'CourtB',C:'CourtC',Center:'Center',Shelter:'Shelter',Cinema:'Cinema'};
 for(const [name,cam] of Object.entries(links)){
    await page.keyboard.press('7');await wait('Site');
    await page.locator('#labels [data-id="'+name+'"]').click();await wait(cam);
 }
 await page.locator('canvas').dblclick({position:mobile?{x:190,y:410}:{x:640,y:400}});
 const picked=await page.locator('#scene').getAttribute('data-focus');
 console.log('Cinema focus',picked);
 assert.match(picked,/RUL_B_Cinema/);
 await page.click('#reset');
 assert.deepEqual(errors,[]);
 writeFileSync('assets/'+(mobile?'mobile':'desktop')+'.json',JSON.stringify({shots,viewport:page.viewportSize(),errors,controls:'passed',links,picked},null,2));
}
}finally{await browser.close()}
