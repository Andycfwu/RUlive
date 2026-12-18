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
 s.scene.rotation.y=32.55*Math.PI/180;s.scene.position.set(12.6234,34.141,3.9053)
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
 await p.route('**/*',r=>r.request().url().endsWith('.glb')?r.fulfill({path:'../master-round-6/field-2026-12-17/originals/Beck NE.glb',contentType:'model/gltf-binary'}):r.fulfill({body:'<body></body>',contentType:'text/html'}))
 p.on('pageerror',e=>console.log(e.message.slice(0,200)));await p.goto('http://127.0.0.1:4177/');await p.addScriptTag({content:code})
 await p.waitForFunction(()=>!!window.look)
 for(const [name,q] of Object.entries({
  patches:[[11.22,37.04,6.5],[11.22,35,6.5],71],
  slab:[[9.16,38.10,1.26],[9.16,34.08,1.26],38],
  top:[[18.5,37,1.65],[13.1,35.55,2.55],69],cross:[[16.94,36.86,3.65],[11.4,35.6,3.6],75],
  door:[[8.47,35.51,2.36],[8.45,35.15,-.2],62],ramp:[[9.68,35.67,2.4],[9.83,35.01,10],68],
  back:[[11.15,36.24,11.2],[11,35.38,2.7],72],stair:[[13.55,36.92,1.34],[8.28,34.88,1.42],65],
  turn:[[9.58,35.96,8.64],[10.65,35.54,11.96],73],head:[[11.04,36.94,3.5],[16.5,35.88,3.07],76]
 })){
  await p.evaluate(q=>window.look(q),q);await p.screenshot({path:'build/raw-'+name+'.png'})
 }
 }finally{await b.close()}
})()
