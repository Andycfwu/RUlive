import fs from 'node:fs'
import http from 'node:http'
import {chromium} from '../../../../master-round-5/node_modules/playwright-core/index.mjs'
const T='../../../master-round-5/node_modules/three/'
const mode=process.argv[2]||''
const shots={
 Fork:[[-15,10.8,39.37],[7,4.85,40.24],55],
 Approach:[[8.7,26.2,39.27],[12.4,1.96,40.6],37],
 Address:[[5.4,12.75,39.47],[.65,4,40.1],52],
 Entry:[[5,15.7,39.46],[4.6,0,40.02],49],
 Wall:[[-1.5,8.35,39.43],[10.8,5.7,39.9],53],
 Slots:[[37,55,36.93],[37,4,39.83],46],
 Notch:[[76,-2.5,35.23],[65,-2.7,36.62],50],
 Lower:[[80,-14,34.7],[65,-6.45,37.72],53],
 Field:[[35,-62,35.47],[33,-18,39.43],48],
 Hedge:[[47,-31,35.36],[35,-17.5,38.37],50],

 Grazing:[[18,-18.78,36.15],[24,-17.60,36.54],39],
 Reveal:[[29,-21.5,36.15],[31,-17.6,36.04],42],
 Roof:[[26,-31,52],[12,-9,48.9],29],
 End:[[-36,13,39.25],[-21.4,-2.95,40.32],50],
 Step:[[-16,-42,36.89],[7,-18,40.26],50],
 Aerial:[[68,60,78],[21,-5,39],42],
 Sill:[[70,-3.44,35.48],[64.7,-2.7,35.27],51],
 Base:[[73,-30,34.72],[53,-18,37.9],53]
}
fs.writeFileSync('previews/cameras.json',JSON.stringify(shots,null,2))
const files={'a.glb':mode==='Before-'?'../round-1/model.glb':mode==='Trial-'?'previews/NotchStudy.glb':'model.glb','context.glb':'previews/StudyGround.glb'}
const server=http.createServer((req,res)=>{
 let key=req.url.slice(1)
 if(!key)return res.end('<style>body{margin:0}</style><script type="importmap">{"imports":{"three":"/build/three.module.js","three/addons/":"/examples/jsm/"}}</script>')
 if(Object.hasOwn(files,key))return fs.createReadStream(files[key]).pipe(res)
 if(/^(examples|build)\/[\w/.-]+\.js$/.test(key)&&!key.includes('..')){
   res.setHeader('Content-Type','text/javascript');return fs.createReadStream(T+key).pipe(res)
 }
 res.writeHead(404);res.end()
}).listen(0,'127.0.0.1')
const b=await chromium.launch({executablePath:process.env.CHROMIUM||process.env.HOME+'/Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell',args:['--enable-unsafe-swiftshader','--use-angle=swiftshader']})
try{
 const page=await b.newPage(),errors=[]
 page.on('pageerror',e=>errors.push(e.message))
 page.on('console',m=>{if(m.type()==='error')errors.push(m.text())})
 await page.goto('http://127.0.0.1:'+server.address().port)
 console.log(b.version(),files['a.glb'])
 console.log(await page.evaluate(async()=>{
  const T=await import('three'),{GLTFLoader}=await import('three/addons/loaders/GLTFLoader.js')
  const loader=new GLTFLoader(),scene=new T.Scene(),r=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true})
  const root=(await loader.loadAsync('/a.glb')).scene
  if(!root.getObjectByName('RUL_BECK'))throw Error('Root')
  const context=(await loader.loadAsync('/context.glb')).scene;scene.add(root,context)
  r.setSize(1200,750);document.body.appendChild(r.domElement)
  scene.traverse(o=>{if(o.isMesh){o.receiveShadow=true;o.castShadow=true;o.material.shadowSide=T.DoubleSide}})
  context.traverse(o=>{if(o.isMesh && !o.name.includes('ForkStudy'))o.castShadow=false})
  const p=([x,y,h])=>new T.Vector3(-119.314137+.80519385*x+.59301169*y,h-35,267.418247+.59301169*x-.80519385*y)
  const sun=new T.DirectionalLight(0xfff6ea,2.22)
  sun.target.position.copy(p([25,-6,37]));sun.position.copy(p([85,-47,118]))
  sun.castShadow=true;sun.shadow.mapSize.set(2048,2048)
  Object.assign(sun.shadow.camera,{left:-60,right:60,top:58,bottom:-58,near:5,far:180})
  sun.shadow.camera.updateProjectionMatrix();sun.shadow.normalBias=.036;sun.shadow.bias=-.00052
  scene.add(sun,sun.target,new T.HemisphereLight(0xe7f0ff,0xfff7ea,2.08))
  r.shadowMap.enabled=true;r.shadowMap.type=T.PCFSoftShadowMap
  scene.background=new T.Color(0xdce9f1);scene.fog=new T.Fog(0xdce9f1,124,205)
  window.shot=([eye,look,f])=>{
   const cam=new T.PerspectiveCamera(f,1.6,.08,400)
   cam.position.copy(p(eye));cam.lookAt(p(look));r.render(scene,cam)
   if(r.getContext().isContextLost())throw Error('WebGL context lost')
   return r.domElement.toDataURL().split(',')[1]
  }
  return new T.Box3().setFromObject(root).getSize(new T.Vector3()).toArray()
 }))
 for(let [key,cam] of Object.entries(shots)){
   if(mode==='Trial-'&&!['Notch','Sill','Lower'].includes(key)) continue
   const png=await page.evaluate(cam=>window.shot(cam),cam)
   fs.writeFileSync('previews/'+mode+key+'.png',Buffer.from(png,'base64'))
   console.log(key)
 }
 if(errors.length)throw Error(errors.join('\n'))
}finally{await b.close();server.close()}
