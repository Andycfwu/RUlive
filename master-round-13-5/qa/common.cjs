const fs=require('fs'),crypto=require('crypto'),path=require('path')
const url='http://127.0.0.1:4335',receipt=require('../proof/master.json'),base=receipt.baseline
const m=require('../manifest.json'),get=fs.readFileSync,hash=b=>crypto.createHash('sha256').update(b).digest('hex'),build=hash(get('proof/master.json')).slice(0,12)
const routes=new Map(),faults=[],write=(p,v)=>fs.writeFileSync(p,JSON.stringify(v,null,1))
for(const [k,h] of Object.entries(receipt.files))routes.set(k==='cache/view.js'?'/view.js':'/'+k,{h})
for(const [name,h] of Object.entries(receipt.maps))routes.set('/modules/MAP/map/'+name,{h})
for(const a of [...m.assets,...m.comparison,...Object.values(receipt.mobile),...Object.values(receipt.landmarks)])routes.set('/'+a.path,{h:a.sha256})
for(const k of ['search.json','runtime.json'])routes.set('/'+k,{h:m.files[k]})
routes.set('/manifest.json',{h:base})
routes.set('/',{h:hash(get('modules/APP/index.html','utf8').replaceAll('"./host.','"/modules/APP/host.'))})
routes.set('/peers.json',{h:hash(JSON.stringify({REG:true,WAY:true,MAP:true,FOOD:true,BUS:true}))})
const launch=async cb=>{const b=await require('../preview-test.cjs').launch(false);try{await cb(b)}finally{await b.close()}}
const payload=(id,w)=>{const row=m.assets.find(v=>v.id===id&&v.lod===2);return w<720&&receipt.mobile[row?.sha256]?.sha256||row?.sha256}
async function page(b,w,contextOptions={}){
 const mobile=w<700,ctx=await b.newContext({viewport:{width:w,height:w===390?844:w===320?700:860},deviceScaleFactor:1,isMobile:mobile,hasTouch:mobile,serviceWorkers:'block',...contextOptions})
 const p=await ctx.newPage();p.setDefaultTimeout(5000)
 await p.addInitScript(()=>{
  if(window!==top)return
  const load=async()=>{
    const names=['APP','REG','BUS','FOOD','WAY','MAP'],modules={}
    await Promise.all(names.map(async id=>{modules[id]=await import('/modules/'+id+'/index.mjs')}))
    const assets={catalog:'/search.json',runtime:'/runtime.json',manifest:'/manifest.json',mapBase:'/modules/MAP/map/'}
    const qa=window.QA={modules,assets,api:window.app,issues:[],destroy(){this.api?.destroy();this.api=null},mount(){this.api=window.app=modules.APP.mountApp(document.querySelector('#app'),{modules})}}
    if(new URLSearchParams(location.search).has('contract'))qa.destroy()
    qa.ready=true
  }
  const timer=setInterval(()=>{if(window.app?.getState){clearInterval(timer);load()}},10)
 })
 const net=[],errors=[],denied=[],cdp=await ctx.newCDPSession(p),ids=new Map()
 await cdp.send('Network.enable')
 await cdp.send('Network.setBlockedURLs',{urls:['https://*','http://*/*'].slice(0,1)})
 await cdp.send('Fetch.enable',{patterns:[{urlPattern:'http*',requestStage:'Request'}]})
 cdp.on('Fetch.requestPaused',async e=>{const link=e.request.url,ok=link.startsWith(url+'/')
 if(ok&&!routes.has(new URL(link).pathname))return cdp.send('Fetch.fulfillRequest',{requestId:e.requestId,responseCode:404,body:''}).catch(()=>{})
 if(!ok)denied.push(link.split('?')[0])
 await cdp.send(ok?'Fetch.continueRequest':'Fetch.failRequest',ok?{requestId:e.requestId}:{requestId:e.requestId,errorReason:'BlockedByClient'}).catch(()=>{})})
 cdp.on('Network.requestWillBeSent',e=>{if(!e.request.url.startsWith('http'))return
 const a={url:e.request.url.split('?')[0],path:new URL(e.request.url).pathname};net.push(a);ids.set(e.requestId,a);if(!e.request.url.startsWith(url+'/'))denied.push(a.url)})
 cdp.on('Network.responseReceived',e=>{const a=ids.get(e.requestId);if(a){a.status=e.response.status;a.version=e.response.headers['X-RuLive-Build'];a.cache=!!e.response.fromDiskCache;a.sha=e.response.headers['X-Content-SHA256']||e.response.headers['x-content-sha256']}})
 cdp.on('Network.loadingFinished',e=>{const a=ids.get(e.requestId);if(a)a.wire=e.encodedDataLength})
 p.on('pageerror',e=>errors.push(e.message));p.on('console',m=>{if(m.type()==='error')errors.push(m.text().slice(0,200))})
 return {p,ctx,net,errors,denied,cdp}
}
module.exports={fs,url,get,hash,m,base,build,write,routes,faults,launch,page,payload}
