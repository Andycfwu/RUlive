const {chromium}=require('../../master-round-5/node_modules/playwright-core'),fs=require('node:fs'),path=require('node:path')
process.chdir(__dirname+'/..')
const source=`
import * as T from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
let loader=new GLTFLoader(),renderer=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true}),scene=new T.Scene()
renderer.setSize(1152,812)
document.body.style.margin=0; document.body.appendChild(renderer.domElement)
scene.background=new T.Color(0x8ca0b2)
loader.load('/scan.glb',s=>{
 s.scene.rotation.y=155.9*Math.PI/180;s.scene.position.set(20.73,35.580,-3.72)
 s.scene.traverse(m=>{if(m.isMesh)m.material=new T.MeshBasicMaterial({map:m.material.map})})
 scene.add(s.scene)
 window.look=([a,t,z])=>{const c=new T.PerspectiveCamera(z,1152/812,.02,70)
 c.position.fromArray(a);if(a[2]===t[2])c.up.set(0,0,-1);c.lookAt(...t);renderer.render(scene,c)}
})
`
const code=require('../../master-round-5/node_modules/esbuild').buildSync({stdin:{contents:source,resolveDir:path.resolve('../master-round-5')},bundle:true,write:false}).outputFiles[0].text
;(async()=>{
 const cache=process.env.HOME+'/Library/Caches/ms-playwright'
 const shells=fs.existsSync(cache)?fs.readdirSync(cache).filter(n=>n.startsWith('chromium_headless_shell-')).sort().reverse():[]
 const exec=process.env.CHROME||shells.map(n=>cache+'/'+n+'/chrome-headless-shell-mac-arm64/chrome-headless-shell').find(f=>fs.existsSync(f))||chromium.executablePath()
 const b=await chromium.launch({executablePath:fs.existsSync(exec)?exec:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',args:['--enable-unsafe-swiftshader','--no-sandbox','--use-angle=swiftshader']})
 try{
 const p=await b.newPage({viewport:{width:1152,height:812}})
 await p.route('**/*',r=>r.request().url().endsWith('.glb')?r.fulfill({path:'../master-round-6/field-2026-12-17/originals/Carr entrance.glb',contentType:'model/gltf-binary'}):r.fulfill({body:'<body></body>',contentType:'text/html'}))
 p.on('pageerror',e=>console.log(e.message.slice(0,200)));await p.goto('http://127.0.0.1:4177/');await p.addScriptTag({content:code})
 await p.waitForFunction(()=>!!window.look)
 for(const [name,q] of Object.entries({
  door:[[10,37.62,-.64],[10,36.98,-7.23],49],
  boxes:[[6.44,37.2,-2.68],[6.55,36.51,-6.9],60],
  bench:[[4.2,37.8,1.6],[4.2,36.19,-2.5],72],
  locker:[[12.42,37.35,3.9],[12.57,36.71,-.8],60],
  side:[[16.74,37.4,-2.36],[27.7,36.75,-4.71],75],
  other:[[42.5,37.31,-3.68],[29.9,36.89,-4.1],74],
  end:[[39.92,37.53,-3.55],[44.8,35.95,-3.55],80],
  tip:[[4.7,37.5,-3.55],[-1,35.82,-3.55],78],
  front:[[9.6,37.14,-5.85],[12.64,36.69,.05],74],
  back:[[31.2,37.44,-1.47],[31.57,36.74,-7.11],82],
  table:[[22.6,37.47,-1.4],[22.6,36.55,-6.54],85],
 })){
  await p.evaluate(q=>window.look(q),q);await p.screenshot({path:'build/raw-'+name+'.png'})
 }
 }finally{await b.close()}
})()
