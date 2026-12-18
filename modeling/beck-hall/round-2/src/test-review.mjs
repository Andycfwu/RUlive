import {chromium} from '../../../../master-round-5/node_modules/playwright-core/index.mjs'
import {pathToFileURL} from 'node:url'
const b=await chromium.launch({executablePath:process.env.CHROMIUM||process.env.HOME+'/Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell'})
try{
 const p=await b.newPage()
 await p.goto(pathToFileURL('previews/Compare.html').href)
 console.log(await p.evaluate(async()=>{
 const select=document.querySelector('select'),r=document.querySelector('input')
 for(const opt of select.options){
  select.value=opt.value;select.onchange()
  await Promise.all([...document.images].map(i=>i.decode()))
 }
 r.value=67;r.oninput()
 if(document.querySelector('figure').style.getPropertyValue('--cut')!=='67%')throw Error('Slider')
 return select.options.length+' views decoded and slider passed'
 }))
}finally{await b.close()}
