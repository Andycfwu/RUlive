import {chromium} from '../../../phase-3a/node_modules/playwright-core/index.mjs'
import fs from 'node:fs'
import http from 'node:http'
const draft=process.argv.includes('--block')
const root='../../phase-3a/node_modules/three/'
const server=http.createServer((req,res)=>{
 const url=req.url.slice(1)
 if(!url)return res.end('<style>body{margin:0}</style><script type="importmap">{"imports":{"three":"/build/three.module.js"}}</script>')
 if(url==='favicon.ico')return res.end()
 if (!/^(a\.glb|(build|examples)\/[A-Za-z0-9_./-]+\.js)$/.test(url)||url.includes('..')){res.statusCode=404;return res.end()}
 res.setHeader('Content-Type',url==='a.glb'?'model/gltf-binary':'text/javascript')
 res.end(fs.readFileSync(url==='a.glb'?draft?'.work/block.glb':'model.glb':root+url.replaceAll('..','')))
}).listen(0,'127.0.0.1')
await new Promise(r=>server.once('listening',r))
const b=await chromium.launch({executablePath:'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',args:['--enable-unsafe-swiftshader','--use-angle=swiftshader']})
try{
const page=await b.newPage({viewport:{width:1440,height:904}})
page.on('console',m=>console.log(m.text()))
page.on('pageerror',console.error)
await page.goto('http://127.0.0.1:'+server.address().port)
await page.evaluate(async()=>{
 const T=await import('three'),{GLTFLoader}=await import('/examples/jsm/loaders/GLTFLoader.js')
 const s=new T.Scene(),r=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true})
 r.setSize(1440,904);document.body.appendChild(r.domElement)
 const model=(await new GLTFLoader().loadAsync('/a.glb')).scene;s.add(model)
 const a=36.4*Math.PI/180,c=Math.cos(a),k=Math.sin(a),pt=([x,y,z])=>new T.Vector3(65+c*x+k*y,z-35,4+k*x-c*y)
 s.background=new T.Color(0xc4d8e4)
 const env=new T.Scene();env.background=new T.Color(0xc7d9e9)
 for(let i=0;i<32;i++){
 const m=new T.Mesh(new T.BoxGeometry(4,3+i%5,4),new T.MeshBasicMaterial({color:i%3?0x283a45:0xe0d8cd}))
 m.position.set(18*Math.cos(i*.2),1,18*Math.sin(i*.2));env.add(m)}
 s.environment=new T.PMREMGenerator(r).fromScene(env,.032).texture
 s.environmentIntensity=.58
 r.shadowMap.enabled=true;r.shadowMap.type=T.PCFSoftShadowMap
 model.traverse(o=>{if(o.isMesh)o.castShadow=o.receiveShadow=true})
 const light=new T.DirectionalLight(0xfff5eb,2.25);s.add(light,light.target)
 light.castShadow=true;light.shadow.mapSize.set(4096,4096);light.shadow.normalBias=.023;light.shadow.bias=-.00005
 s.add(new T.HemisphereLight(0xe3eeff,0xffe8cd,.79))
 const floor=new T.Mesh(new T.PlaneGeometry(1500,1500),new T.MeshStandardMaterial({color:0xc5bfb3}));floor.rotation.x=-Math.PI/2;floor.receiveShadow=true;s.add(floor)
 window.shot=(e,t,f,w,rev=false)=>{
 const cam=new T.PerspectiveCamera(2*Math.atan(904/1440*18/f)*180/Math.PI,1440/904,.12,700)
 cam.position.copy(pt(e));cam.lookAt(pt(t))
 light.target.position.copy(pt(t));light.position.copy(pt(t)).add(new T.Vector3(rev?-95:22,79,105))
 Object.assign(light.shadow.camera,{left:-w,right:w,top:w,bottom:-w,near:.2,far:310});light.shadow.camera.updateProjectionMatrix()
 r.render(s,cam);console.log(r.info.render.triangles,r.info.memory.textures)
 }
})
const shots={Oblique:[[-77.5,-74.1,48],[-114,-80,48.8],21,40],Shops:[[-102,-38,36.62],[-114,-23,38.7],25,27],Aerial:[[-38,-86,147],[-114,-63,39],23,93],Tower:[[-78,-75,48],[-114,-80,48.8],21,40],Street:[[-72,-119,36.7],[-116,-71,44],24,76],Entry:[[-99,-88,37.4],[-113,-80,39],29,21],Passage:[[-109,-92,36.9],[-128,-92,37.6],22,24],Reverse:[[-223,-64,55],[-126,-66,46],19,91,true],Return:[[-65,-60,38],[-102,-13,46],24,70],Clock:[[-92,-91,49],[-115,-80,53],32,28],NorthPassage:[[-109,-72.95,36.9],[-128,-72.95,37.5],23,23]}
for(const [name,args] of Object.entries(shots)){
 if(draft&&!['Tower','Street','Passage'].includes(name))continue
 await page.evaluate(a=>window.shot(...a),args)
 await page.screenshot({path:'previews/'+(draft?'Before-':'')+name+'.png'})
}
}finally{await b.close();server.close()}
