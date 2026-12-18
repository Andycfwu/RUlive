import {chromium} from 'playwright-core';
import {pathToFileURL} from 'node:url';
import {writeFileSync as write} from 'node:fs';
import assert from 'node:assert/strict';
const browser=await chromium.launch({executablePath:process.env.CHROMIUM,channel:process.env.CHROMIUM?undefined:'chrome'});
const results=[];
try{
 for(const viewport of [{width:1280,height:850},{width:390,height:844}]){
  const page=await browser.newPage({viewport,offline:true});
  const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.goto(pathToFileURL('audit/index.html').href);
  const seen=new Set();
  for(const b of await page.locator('nav button').all()){
    const id=await b.getAttribute('value');
    await b.click();
    await page.waitForFunction(id=>document.querySelector('select').value.startsWith(id+'-'),id);
    const options=await page.locator('option').evaluateAll(opts=>opts.map(o=>o.value));
    for(const o of options){
     await page.selectOption('select',o);
     await page.waitForFunction(o=>document.getElementById('after').src.endsWith('/'+o.slice(4)+'.png'),o);
     await page.evaluate(async()=>{
       await Promise.all([...document.images].map(el=>el.decode()));
       if([...document.images].some(e=>e.naturalWidth!==1120||e.naturalHeight!==700))throw Error('Wrong image size');
       if(document.body.scrollWidth>innerWidth)throw Error('Horizontal overflow');
     });
     seen.add(o);
    }
  }
  assert.equal(seen.size,20);
  await page.selectOption('select','LSC-crossing-detail');
  await page.locator('.switch button').last().click();
  assert.equal(await page.inputValue('input'),'0');
  await page.locator('.switch button').nth(1).click();
  await page.locator('input').focus();await page.keyboard.press('ArrowRight');
  assert.equal(await page.inputValue('input'),'51');
  await page.screenshot({path:'build/compare-'+viewport.width+'.png'});
  results.push({viewport,count:seen.size,errors});
  assert.deepEqual(errors,[]);
  await page.close();
 }
 write('audit/controls.json',JSON.stringify(results,null,2)+'\n');
}finally{await browser.close()}
