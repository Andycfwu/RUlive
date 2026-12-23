import {mountApp} from './index.mjs'
import {touchOnly} from './device.mjs'
const modules={}

await Promise.all(['REG','MAP','FOOD','BUS','WAY'].map(async id=>{if(id!=='WAY'||!touchOnly)try{modules[id]=await import('/modules/'+id+'/index.mjs')}catch{console.warn(id+' module unavailable')}}))
window.app=mountApp(document.getElementById('app'),{modules})
window.addEventListener('pagehide',e=>{if(!e.persisted)window.app.destroy()})
