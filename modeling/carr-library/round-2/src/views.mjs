import fs from 'node:fs'
import http from 'node:http'
import {chromium} from '../../../../master-round-5/node_modules/playwright-core/index.mjs'
const T='../../../master-round-5/node_modules/three/'
const mode=process.argv[2]||''
const shots={
 End:[[-9,46,37.17],[1,46,39.55],61],
 Grid:[[2,46,37.2],[12,46,40.5],55],
 Mid:[[53,24.8,37.06],[42,24.8,39.52],54],
 Side:[[48,43,37.11],[42,28,39.2],57],
 Junction:[[28,79,37.02],[21,49,39.72],53],
 P01:[[40,59,37.12],[31,48.3,39.85],63],
 Entry:[[32.74,52,37.24],[32.74,42.6,37.98],43],
 Name:[[38,55,37.23],[36,49.3,41.36],58],
 Reverse:[[32.72,43.54,37.24],[25,54,38.49],68],
 Dining:[[-23,56,37],[0,30,39.43],50],
 Lawn:[[-24,25,36.73],[0,25,39.82],69],
 Ribbon:[[-7,38,36.96],[0,32,39.8],61],
 Tillett:[[67,35,37.05],[42,25,39.83],65],
 Low:[[29,-24,33.63],[21,0,37.43],63],
 Return:[[54,-12,35.5],[38,10,38.2],56],
 Aerial:[[-26,89,87],[21,25,39],40],
 Roof:[[58,6,70],[22,25,45],32],
 Sill:[[31,44.6,36.1],[32.7,42.55,36.17],52]
}
for(let i=0;i<9;i++)shots['Pass'+i]=[[29+i*.93,46,37.24],[32.73,42.59,37.48],62]
fs.writeFileSync('previews/cameras.json',JSON.stringify(shots,null,2))
const files={'a.glb':mode?'../../../master-round-6/assets/Livingston.glb':'.work/comparison.glb'}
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
  if(!root.getObjectByName('RUL_CARR'))throw Error('Root')
  scene.add(root);for(const n of root.children)if(/Datum/.test(n.name)||n.name.startsWith('RUL_')&&n.name!=='RUL_CARR')n.visible=false
  r.setSize(1024,640);document.body.appendChild(r.domElement)
  scene.traverse(o=>{if(o.isMesh){o.receiveShadow=true;o.castShadow=true;o.material.shadowSide=T.DoubleSide}})
  r.shadowMap.autoUpdate=false;r.shadowMap.needsUpdate=true
  const p=([x,y,h])=>new T.Vector3(37.349599+.80713869*x+.59036187*y,h-35,329.401177+.59036187*x-.80713869*y)
  const sun=new T.DirectionalLight(0xfff6ea,1.89)
  sun.target.position.copy(p([21,25,37]));sun.position.copy(p([-19,91,112]))
  sun.castShadow=true;sun.shadow.mapSize.set(2048,2048)
  Object.assign(sun.shadow.camera,{left:-60,right:60,top:58,bottom:-58,near:5,far:180})
  sun.shadow.camera.updateProjectionMatrix();sun.shadow.normalBias=.036;sun.shadow.bias=-.00052
  scene.add(sun,sun.target,new T.HemisphereLight(0xe7f0ff,0xfff7ea,1.56))
  r.shadowMap.enabled=true;r.shadowMap.type=T.PCFSoftShadowMap
  scene.background=new T.Color(0xdce9f1);scene.fog=new T.Fog(0xdce9f1,124,205)
  // Preview-only neutral studio sky. Broad reflections without photographed context.
  const width=512,height=256,tex=new Float32Array(width*height*4)
  for(let y=0;y<height;y++)for(let x=0;x<width;x++){
    const a=2*Math.PI*x/width,el=Math.PI*(y/height-.5)
    const edge=.075+.07*Math.sin(11*a)+.045*Math.cos(29*a)+.04*Math.sin(55*a)
    const band=el<-.09 ? [.36,.33,.25] : el<edge ? [.085,.115,.11] :
        [2.1-1.04*el,2.34-.99*el,2.6-.76*el]
    tex.set([...band,1],4*(y*width+x))
  }
  const env=new T.DataTexture(tex,width,height,T.RGBAFormat,T.FloatType)
  env.mapping=T.EquirectangularReflectionMapping;env.needsUpdate=true
  scene.environment=env;scene.environmentIntensity=.3
  window.shot=([eye,look,f])=>{
   const cam=new T.PerspectiveCamera(f,1.6,.08,400)
   cam.position.copy(p(eye));cam.lookAt(p(look));r.render(scene,cam)
   if(r.getContext().isContextLost())throw Error('WebGL context lost')
   return r.domElement.toDataURL().split(',')[1]
  }
  return new T.Box3().setFromObject(root.getObjectByName("RUL_CARR")).getSize(new T.Vector3()).toArray()
 }))
 for(let [key,cam] of Object.entries(shots)){
   if(key.startsWith("Pass")&&Number(key.slice(4))%2) continue
   const png=await page.evaluate(cam=>window.shot(cam),cam)
   fs.writeFileSync('previews/'+mode+key+'.png',Buffer.from(png,'base64'))
   console.log(key)
 }
 if(errors.length)throw Error(errors.join('\n'))
}finally{await b.close();server.close()}
