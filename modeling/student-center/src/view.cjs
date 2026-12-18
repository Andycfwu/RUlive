const fs=require('fs'),{chromium}=require('../../../phase-3a/node_modules/playwright-core')
const root=process.cwd()+'/../../phase-3a/node_modules/three/'
;(async()=>{
 const browser=await chromium.launch({...(process.env.CHROME?{executablePath:process.env.CHROME}:{channel:'chrome'}),args:['--enable-unsafe-swiftshader','--use-angle=swiftshader']})
 try{
 const page=await browser.newPage({viewport:{width:1120,height:700}})
 page.on('console',m=>console.log(m.text()))
 await page.route('http://localhost/**',r=>{
 let p=new URL(r.request().url()).pathname
 if(p=='/terrain.bin')return r.fulfill({path:'.work/terrain.bin',contentType:'application/octet-stream'})
 if(p=='/')return r.fulfill({contentType:'text/html',body:'<style>body{margin:0}</style><script type=importmap>{"imports":{"three":"/build/three.module.js"}}</script>'})
 return r.fulfill({path:p=='/model.glb'?(process.argv[2]=='first-'?'first/model.glb':'model.glb'):root+p,contentType:p.endsWith('js')?'text/javascript':'model/gltf-binary'})
 })
 await page.goto('http://localhost/')
 await page.evaluate(async()=>{
 const T=await import('three'),{GLTFLoader}=await import('/examples/jsm/loaders/GLTFLoader.js')
 const scene=new T.Scene(),cam=new T.PerspectiveCamera(48,1.6,.1,600),r=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true})
 r.setSize(1120,700);document.body.append(r.domElement)
 scene.background=new T.Color(0xc6deeb)
 const g=(await new GLTFLoader().loadAsync('/model.glb')).scene
 scene.add(g,new T.HemisphereLight(0xfffaff,0xefe3db,1.96))
 const sun=new T.DirectionalLight(0xfff5de,1.96);scene.add(sun)
 r.shadowMap.enabled=true;sun.castShadow=true;sun.shadow.mapSize.set(1024,1024)
 Object.assign(sun.shadow.camera,{left:-74,right:74,top:74,bottom:-74,near:1,far:350});sun.shadow.normalBias=.026
 g.traverse(m=>{if(m.isMesh)m.castShadow=m.receiveShadow=true})
 const pt=(u,v,h)=>new T.Vector3(29.327069+.809017*u+.587785*v,h-35,217.628071+.587785*u-.809017*v)
 const terrain=new T.BufferGeometry()
 terrain.setAttribute('position',new T.BufferAttribute(new Float32Array(await (await fetch('/terrain.bin')).arrayBuffer()),3))
 terrain.computeVertexNormals()
 const floor=new T.Mesh(terrain,new T.MeshStandardMaterial({color:0xc0baa9,side:T.DoubleSide}))
 floor.receiveShadow=true;scene.add(floor,sun.target)
 window.show=(a,b,h,f)=>{
 cam.fov=f;cam.updateProjectionMatrix();cam.position.copy(pt(...a));cam.lookAt(pt(...b))
 sun.target.position.copy(pt(38,52,37));sun.position.copy(pt(120,a[1]>90?155:-50,145))
 r.render(scene,cam)
 }
 })
 for(let [k,args] of Object.entries({threshold:[[38.6,104,37.65],[38.6,98.65,37.18],0,46],plazaDoor:[[60.7,19.5,36.7],[60.7,25.75,36.9],0,56],soffit:[[41.5,108,38.1],[40.8,98.5,38.9],0,45],side:[[30,109,38.3],[38,101,38.85],0,50],street:[[50,129,38.3],[50,98,40.1],36.67,45],entrance:[[40.5,115,38.3],[41.3,99,40.1],36.67,42],reverse:[[107,-30,51],[35,39,39],34.8,50],court:[[72,11,36.86],[57,21,39.7],35.26,62],roof:[[-32,103,132],[38,50,40],34.8,58]})){
 if(process.argv[3]&&!process.argv[3].split(',').includes(k))continue
 console.log(k);await page.evaluate(args=>show(...args),args)
 await page.screenshot({path:'previews/'+(process.argv[2]||'')+k+'.png'})
 }
 }finally{await browser.close()}
})()
