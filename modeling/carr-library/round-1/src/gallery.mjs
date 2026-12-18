import {chromium} from '../../../../master-round-5/node_modules/playwright-core/index.mjs'
import {pathToFileURL} from 'node:url'
const b=await chromium.launch({executablePath:process.env.CHROMIUM||process.env.HOME+'/Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell'})
try{
 const p=await b.newPage()
 await p.goto(pathToFileURL('previews/index.html').href)
 for(let i=0;i<14;i++){
   await p.locator('#next').click()
   await p.evaluate(async()=>{for(let im of document.images){await im.decode();if(im.naturalWidth!==1024) throw Error(im.src)}})
 }
 await p.locator('#run').click()
 await p.waitForFunction(()=>+document.getElementById('scrub').value>=2)
 await p.locator('#run').click()
 await p.setViewportSize({width:390,height:820})
 if(!await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))throw Error('mobile overflow')
 console.log('Gallery verified, 14 camera pairs, lateral playback, 390 px layout')
}finally{await b.close()}
