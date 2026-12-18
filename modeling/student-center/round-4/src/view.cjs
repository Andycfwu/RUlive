const fs=require('fs'),master='../../../master-round-4/',root=master+'node_modules/three/'
const {chromium}=require('../'+master+'node_modules/playwright-core')
const before=process.argv[2]==='before',shots=require('../.work/shots.json')
;(async()=>{
 const browser=await chromium.launch({...(process.env.CHROME?{executablePath:process.env.CHROME}:{channel:'chrome'}),args:['--enable-unsafe-swiftshader','--use-angle=swiftshader']})
 try{
 const page=await browser.newPage({viewport:{width:1240,height:800},offline:true})
 const errors=[]
 page.on('pageerror',e=>errors.push(e.message))
 page.on('console',m=>{if(m.type()==='error')errors.push(m.text())})
 await page.route('http://localhost/**',r=>{
  let p=new URL(r.request().url()).pathname
  if(p=='/')return r.fulfill({contentType:'text/html',body:'<style>body{margin:0}</style><script type=importmap>{"imports":{"three":"/build/three.module.js","three/addons/":"/examples/jsm/"}}</script>'})
  const path=({'/campus.js':master+'review/campus.js','/model.glb':before?'../round-3/model.glb':'model.glb','/ground.glb':'.work/ground.glb'})[p]||root+p
  return r.fulfill({path,contentType:p.endsWith('js')?'text/javascript':'model/gltf-binary'})
 })
 await page.goto('http://localhost/')
 await page.evaluate(async ({vector,patch})=>{
 const T=await import('three'),{GLTFLoader}=await import('three/addons/loaders/GLTFLoader.js'),{campusLight}=await import('/campus.js')
 const scene=new T.Scene(),cam=new T.PerspectiveCamera(48,1.6,.1,600),r=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true})
 document.body.append(r.domElement)
 scene.background=new T.Color(0xdce9f1)
 const loader=new GLTFLoader(),g=(await loader.loadAsync('/model.glb')).scene,ground=(await loader.loadAsync('/ground.glb')).scene
 // Optional local approach study. Read the Piazza UV transform from the master mesh.
 if(patch){
  let piazza
  ground.traverse(m=>{if(m.material?.name==='Piazza')piazza=m})
  const at=piazza.geometry.attributes,verts=at.position,uv=at.uv
  const basis=new T.Matrix3().set(verts.getX(0),verts.getZ(0),1,verts.getX(44),verts.getZ(44),1,verts.getX(300),verts.getZ(300),1).invert()
  const matrix=['getX','getY'].map(fn=>new T.Vector3(uv[fn](0),uv[fn](44),uv[fn](300)).applyMatrix3(basis))
  const geo=new T.BufferGeometry().setAttribute('position',new T.Float32BufferAttribute(patch.pos,3))
  const mapped=[]
  for(let i=0;i<patch.pos.length;i+=3){
   const v=new T.Vector3(patch.pos[i],patch.pos[i+2],1)
   mapped.push(...matrix.map(row=>row.dot(v)))
  }
  geo.setAttribute('uv',new T.Float32BufferAttribute(mapped,2))
  geo.setIndex(patch.preview);geo.computeVertexNormals()
  const mat=piazza.material.clone();mat.polygonOffset=true;mat.polygonOffsetFactor=-1;mat.polygonOffsetUnits=-2
  mat.side=T.DoubleSide
  const pad=new T.Mesh(geo,mat);pad.receiveShadow=true;scene.add(pad)
 }
 campusLight(g)(true)
 scene.add(g,ground,new T.HemisphereLight(0xe7f0ff,0xfff7eb,1.89))
 const sun=new T.DirectionalLight(0xfff6e9,2.39);scene.add(sun,sun.target)
 r.shadowMap.enabled=true;r.shadowMap.type=T.PCFSoftShadowMap;sun.castShadow=true;sun.shadow.mapSize.set(2048,2048)
 Object.assign(sun.shadow.camera,{left:-78,right:78,top:78,bottom:-78,near:70,far:840})
 sun.shadow.camera.updateProjectionMatrix();sun.shadow.normalBias=.025;sun.shadow.bias=-.000055
 g.traverse(m=>{if(m.isMesh)m.castShadow=m.receiveShadow=true})
 ground.traverse(m=>{if(m.isMesh)m.receiveShadow=true})
 const pt=(u,v,h)=>new T.Vector3(29.327069+.809017*u+.587785*v,h-35,217.628071+.587785*u-.809017*v)
 sun.target.position.copy(pt(38,52,37))
 sun.position.set(...vector).applyAxisAngle(new T.Vector3(0,1,0),.36).normalize().multiplyScalar(435).add(sun.target.position)
 window.show=([a,b,f,w,h])=>{
 r.setSize(w,h);cam.aspect=w/h;cam.fov=f;cam.updateProjectionMatrix();cam.position.copy(pt(...a));cam.lookAt(pt(...b))
 r.render(scene,cam)
 if(r.getContext().isContextLost())throw Error('WebGL context lost')
 return r.info.render.triangles
 }
 },{vector:JSON.parse(fs.readFileSync(master+'assets/views.json')).sun,patch:process.argv[2]==='proposal'?JSON.parse(fs.readFileSync('.work/patch.json')):null})
 for(const [k,args] of Object.entries(shots)){
 if(process.argv[3]&&!process.argv[3].split(',').includes(k))continue
 console.log(k,await page.evaluate(a=>show(a),args))
 await page.screenshot({clip:{x:0,y:0,width:args[3],height:args[4]},path:'previews/'+(before?'before-':process.argv[2]==='proposal'?'proposed-':'')+k+'.png'})
 }
 if(errors.length)throw Error(errors.join('\n'))
 }finally{await browser.close()}
})()
