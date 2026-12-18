const path=require('path'),fs=require('fs'),{pathToFileURL}=require('url')
process.chdir(path.join(__dirname,'..'))
const {chromium}=require('../'+'../master-round-5/node_modules/playwright-core')
;(async()=>{
const browser=await chromium.launch({executablePath:process.env.HOME+'/Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell',args:['--enable-unsafe-swiftshader','--no-sandbox','--use-angle=swiftshader']})
try{
const p=await browser.newPage({viewport:{width:1280,height:780},offline:true})
p.on('pageerror',e=>console.log('error',e.message.slice(0,180)))
p.on('console',m=>{if(m.type()==='error')console.log(m.text().slice(0,180))})
await p.setViewportSize({width:1050,height:650})
const html=fs.readFileSync("Livingston.html","utf8").replace('[163,308,598],[162,0,396],47','[34,2.3,179.5],[48.6,4,190],46')
if(!html.includes('[34,2.3'))throw Error('camera')
fs.writeFileSync("tmp/patio.html",html);await p.goto(pathToFileURL(path.resolve("tmp/patio.html")).href);
await p.waitForSelector('canvas[data-camera=east]',{state:'attached'})
await p.addStyleTag({content:'body > :not(canvas){display:none!important}'})
await p.screenshot({path:'previews/patio-now.png'})
}finally{await browser.close()}
})().catch(e=>{console.error(e.message.slice(0,330));process.exitCode=1})
