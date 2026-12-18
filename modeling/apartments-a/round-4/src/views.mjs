import fs from 'node:fs'
import http from 'node:http'
import {chromium} from '../../../../master-round-5/node_modules/playwright-core/index.mjs'
const T='../../../master-round-5/node_modules/three/'
const mode=process.argv[2]||''
const shots={
 Diner:[[-107.3,-108.3,36.69],[-114.44,-107.1,37.24],48],
 Service:[[-138,-101,36.8],[-129,-110,37.38],56],
 SWrear:[[-138,-93.8,37],[-127,-94.3,38.9],65],
 SWfront:[[-105,-94.2,36.8],[-122,-94.8,38.4],54],
 NErear:[[-137,-72,37],[-118,-72,38],56],
 NEfront:[[-105,-70,36.85],[-121,-70,38.5],57],
 Hoja:[[-106,-58.78,36.65],[-114.4,-58.4,37.29],45],
 Pair40:[[-106,-14,36.66],[-114,-13.7,37.14],47],
 Wide:[[-103,-16,36.7],[-112,-9.2,37.5],66],
 Elbow:[[-106,-14,36.67],[-112,-7.1,37.39],55],
 Key:[[-108,-12,36.69],[-109,-4.87,37.14],43],
 Qdoba:[[-86,-14,36.7],[-84,-4.7,37.2],43],
 Turn:[[-72,-10,36.72],[-80,-4.7,38],56],
 Shade:[[-75,-7.3,36.72],[-79,-4.7,38.9],63],
 Street:[[-62,-25,36.76],[-88,-3,45],59],
 Step:[[-60,-15,41],[-81,-2,50],61],
 Clock:[[-84,-81.1,41],[-115,-81.1,49.4],59],
 Apron:[[-100,-82,37.1],[-115,-81,36.31],49],
 Aerial:[[-13,-65,154],[-113,-65,41],47]
}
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
  if(!root.getObjectByName('RUL_A'))throw Error('Root')
  scene.add(root);for(const n of root.children)if(/Datum/.test(n.name)||n.name.startsWith('RUL_')&&n.name!=='RUL_A')n.visible=false
  r.setSize(1024,640);document.body.appendChild(r.domElement)
  scene.traverse(o=>{if(o.isMesh){o.receiveShadow=true;o.castShadow=true;o.material.shadowSide=T.DoubleSide}})
  r.shadowMap.autoUpdate=false;r.shadowMap.needsUpdate=true
  const p=([x,y,h])=>new T.Vector3(65+Math.cos(36.4*Math.PI/180)*x+Math.sin(36.4*Math.PI/180)*y,h-35,4+Math.sin(36.4*Math.PI/180)*x-Math.cos(36.4*Math.PI/180)*y)
  const sun=new T.DirectionalLight(0xfff6ea,1.89)
  sun.target.position.copy(p([-107,-65,44]));sun.position.copy(p([-42,-117,111]))
  sun.castShadow=true;sun.shadow.mapSize.set(2048,2048)
  Object.assign(sun.shadow.camera,{left:-88,right:88,top:89,bottom:-89,near:5,far:180})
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
   for(const n of root.children)n.visible=n.name==="RUL_A" || (eye[0]!==-27 && !n.name.startsWith("RUL_") && !/Datum/.test(n.name))
   const cam=new T.PerspectiveCamera(f,1.6,.08,400)
   cam.position.copy(p(eye));cam.lookAt(p(look));r.render(scene,cam)
   if(r.getContext().isContextLost())throw Error('WebGL context lost')
   return r.domElement.toDataURL().split(',')[1]
  }
  return new T.Box3().setFromObject(root.getObjectByName("RUL_A")).getSize(new T.Vector3()).toArray()
 }))
 for(let [key,cam] of Object.entries(shots)){
   if(key.startsWith("Pass")&&Number(key.slice(4))%2) continue
   const png=await page.evaluate(cam=>window.shot(cam),cam)
   fs.writeFileSync('previews/'+mode+key+'.png',Buffer.from(png,'base64'))
   console.log(key)
 }
 if(errors.length)throw Error(errors.join('\n'))
}finally{await b.close();server.close()}
