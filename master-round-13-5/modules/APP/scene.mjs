// Only loaded in the dedicated same-origin viewer frame.
// Use Three’s native image element loader in this private realm. A shared bitmap can be closed on LOD retirement while another material still uses it.
Object.defineProperty(window,'createImageBitmap',{value:undefined,configurable:true})
const hidden=document.querySelector('div')
for(const name of 'centers release collapse tag looks lastShot state missing address path compare note north plus minus pad help orbit plan eye stats data scale gallery credit'.split(' ')){
 const e=document.createElement('button');e.id=name;e.textContent=' ';if(name==='north')e.replaceChildren(document.createElement('span'));hidden.append(e)
}
import {touchOnly} from './device.mjs'
const expected='99dc2e99baa7280da107ed5091a93f7a1e8356733dbd4c88c9dc79a6f72e1e8e'
const canvas=document.getElementById('scene')
const fail=()=>{window.sceneError=true;if(!closed&&parent!==window)parent.postMessage('rul-scene-error',location.origin)}
window.addEventListener('error',fail)
canvas.addEventListener('webglcontextlost',fail)
window.addEventListener('keydown',e=>{
 if(e.code==='KeyB'||e.code==='Escape'){e.stopImmediatePropagation();parent.dispatchEvent(new KeyboardEvent('keydown',{code:e.code,key:e.key,repeat:e.repeat}))}
},true)
let closed=false
window.shutdown=()=>{
 closed=true
 try{window.RUN?.unload()}finally{window.sceneContext?.getExtension('WEBGL_lose_context')?.loseContext()}
}
try{
 // Start data transfer concurrently with renderer download and compilation.
 const load=path=>fetch(path).then(r=>{if(!r.ok)throw Error(path);return r})
 const data=Promise.all([load('/search.json').then(r=>r.json()),load('/manifest.json'),load('/runtime.json').then(r=>r.json())])
 data.catch(fail)
 window.RUL={data,hash:expected,touchOnly}
 if(!closed){
  const original=canvas.getContext.bind(canvas)
  canvas.getContext=(...args)=>{const gl=original(...args);if(gl&&args[0]==='webgl2')window.sceneContext=gl;return gl}
  const script=document.createElement('script');script.src='/view.js';script.onerror=fail;document.head.append(script)
 }
}catch{fail()}
