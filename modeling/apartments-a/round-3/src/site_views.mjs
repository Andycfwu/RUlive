// Browser-only comparison. Serve two immutable GLBs independently, never save a scene.
import {chromium} from '../../../../master-round-2/node_modules/playwright-core/index.mjs'
import fs from 'node:fs'
import http from 'node:http'
const base='../../../master-round-2/'
const paths={'site.glb':base+'assets/RuLive-Master.glb','new.glb':process.env.WALK?'../model.glb':'model.glb'}
const audit=JSON.parse(fs.readFileSync(base+'audit/cameras.json')).results
const sun=JSON.parse(fs.readFileSync(base+'assets/views.json')).sun
const shots={}
for(const id of ['Apron','Treads','NorthPassage','Passage','Tower','Shops','Reverse'])shots[id]=audit['A-'+id]
Object.assign(shots,{
 Diner:{uv:[[-108,-110.3,36.71],[-114.44,-107.1,37.24],24]},
 Hoja:{uv:[[-108.2,-55,36.65],[-114.4,-58.1,37.26],24]},
 Single:{uv:[[-108,-11.2,36.65],[-114.37,-7.6,37.26],26]},
 Qdoba:{uv:[[-87,-11,36.7],[-84,-4.7,37.2],24]},
 Cut:{uv:[[-99,-12,36.65],[-101.5,-4.9,37.25],25]},
 Detail:{uv:[[-102,-86,54],[-112.75,-81.125,55.19],45]},
 Key:{uv:[[-107,-11.6,36.69],[-109,-4.87,37.14],25]},
 Pedestrian:{uv:[[-108,-26,36.68],[-114.4,-22.1,37.19],26]},
 Side:{uv:[[-108,-33,36.73],[-114.42,-18,37.15],24]},
 MarketFront:{uv:[[-107,-22,36.68],[-114.41,-22.1,37.12],23]},
 LongFront:{uv:[[-71,-31,44],[-114,-33,45],23]},
 PlazaFront:{uv:[[-4,-59,60],[-114,-59,46.8],18.8]},
 WingFront:{uv:[[-38,-71,54],[-114,-71,46.8],16]},
 FullFront:{uv:[[-81,-81.1,46.4],[-114,-81.1,49.4],21]},
 Corner:{uv:[[-102,-17,36.67],[-112,-6.5,37.25],23]},
 Under:{uv:[[-113.25,-27.5,36.67],[-114.1,-22,39.1],18]},
 Return:{uv:[[-97,-13,36.64],[-94,-5,37.25],21]},
 East:{uv:[[-74,-14,36.72],[-83,-4.89,37.2],24]},
 West:{uv:[[-105,-100,36.7],[-114,-109,37.32],23]},
 Long:{uv:[[-105,-56,36.69],[-114,-52,37.3],24]},
 Market:{uv:[[-106,-31,36.68],[-114,-22,37.19],25]},
 Rear:{uv:[[-139,-83,36.74],[-129,-82,35.94],22]},
 SWCorner:{uv:[[-105,-95,36.59],[-111,-89.3,35.75],25]},
 NECorner:{uv:[[-105,-69,36.75],[-111,-74.65,35.91],24]},
 LowSW:{uv:[[-116,-93.55,36.36],[-111.6,-90.11,35.57],23]},
 Street:{uv:[[-92,-103,37.4],[-115,-78,45],21]},
 Clock:{uv:[[-92,-91,49],[-115,-80,53],32]},
 Storefront:{uv:[[-108,-40,36.8],[-114,-32,37.55],23]},
 BShops:audit['B-Shops']
})
// In-memory view filter avoids decoding unrelated C and Student Center assets.
const ref=fs.readFileSync(paths['site.glb'])
const len=ref.readUInt32LE(12), doc=JSON.parse(ref.toString('utf8',20,20+len))
doc.scenes[0].nodes=doc.scenes[0].nodes.filter(i=>!['RUL_C','RUL_LSC'].includes(doc.nodes[i].name))
const json=JSON.stringify(doc)
if(Buffer.byteLength(json)>len)throw Error('view filter overflow')
ref.fill(32,20,20+len);ref.write(json,20)
const server=http.createServer((req,res)=>{
  const path=req.url.slice(1)
  if(path==='campus.js'){res.setHeader('Content-Type','text/javascript');return fs.createReadStream(base+'review/campus.js').pipe(res)}
  if(!path)return res.end('<style>body{margin:0}</style><script type="importmap">{"imports":{"three":"/build/three.module.js","three/addons/":"/examples/jsm/"}}</script>')
  if(Object.hasOwn(paths,path)){
    res.setHeader('Content-Type','model/gltf-binary')
    if(path==='site.glb')return res.end(ref)
    return fs.createReadStream(paths[path]).pipe(res)
  }
  if(/^(examples|build)\/[\w/.-]+\.js$/.test(path)&&!path.includes('..')){
    res.setHeader('Content-Type','text/javascript')
    return fs.createReadStream(base+'node_modules/three/'+path).pipe(res)
  }
  res.end()
}).listen(0,'127.0.0.1')
const b=await chromium.launch({...(process.env.CHROME?{executablePath:process.env.CHROME}:{channel:'chrome'}),timeout:120000,args:['--enable-unsafe-swiftshader','--use-angle=swiftshader']})
try {
 const page=await b.newPage({viewport:{width:1120,height:700}})
 const errors=[]
 page.on('pageerror',e=>errors.push(String(e)))
 page.on('console',m=>{if(m.type()==='error')errors.push(m.text())})
 console.log(b.version())
 await page.goto('http://127.0.0.1:'+server.address().port)
 await page.evaluate(async sun=>{
   const T=await import('three'),{GLTFLoader}=await import('/examples/jsm/loaders/GLTFLoader.js')
   const loader=new GLTFLoader(),scene=new T.Scene(),r=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true})
   r.setSize(1120,700);document.body.appendChild(r.domElement)
   const site=(await loader.loadAsync('/site.glb')).scene
   const rev=(await loader.loadAsync('/new.glb')).scene
   const prior=site.getObjectByName('RUL_A')
   if(!prior)throw Error('Missing master A')
   const old=prior
   scene.add(site,rev)
   site.traverse(o=>{if(o.userData.layer==='Trees review')o.visible=false})
   const {campusLight}=await import('/campus.js')
   campusLight(scene)(true)
   scene.traverse(o=>{if(o.isMesh){
     if(!o.geometry.attributes.normal)o.geometry.computeVertexNormals()
     o.material.flatShading=!["Crown","GrassSouth","Piazza","WalkSouth","Asphalt"].includes(o.material.name);o.material.shadowSide=T.BackSide
     o.castShadow=!['Road','Walk','Curb','Lawn','Turf','Moss','Joint','Meadow','Lot','Paint'].includes(o.material.name)
     o.receiveShadow=true
   }})
   // Same light settings as master/review/main.js. Round 2 campus environment and default lights.
   scene.background=new T.Color(0xdce9f1);scene.fog=new T.Fog(0xe0e9ec,365,1750)
   const light=new T.DirectionalLight(0xfff6e9,2.39)
   light.target.position.set(53,4,69)
   light.position.fromArray(sun).applyAxisAngle(new T.Vector3(0,1,0),.36).normalize().multiplyScalar(435).add(light.target.position)
   light.castShadow=true;light.shadow.mapSize.set(2048,2048)
   Object.assign(light.shadow.camera,{left:-310,right:310,top:285,bottom:-285,near:70,far:840})
   light.shadow.camera.updateProjectionMatrix();light.shadow.normalBias=.035;light.shadow.bias=-.00026
   scene.add(new T.HemisphereLight(0xe7f0ff,0xfff7eb,1.89),light,light.target)
   r.shadowMap.enabled=true;r.shadowMap.type=T.PCFSoftShadowMap
   const a=36.4*Math.PI/180,c=Math.cos(a),k=Math.sin(a),pt=([x,y,z])=>[65+c*x+k*y,z-35,4+k*x-c*y]
   window.draw=({shot,after})=>{
     old.visible=!after;rev.visible=after
     let {eye,target,fov,uv}=shot
     if(uv){eye=pt(uv[0]);target=pt(uv[1]);fov=360/Math.PI*Math.atan(18/1.6/uv[2])}
     const cam=new T.PerspectiveCamera(fov,1.6,.16,2200)
     cam.position.fromArray(eye);cam.lookAt(...target);r.render(scene,cam);if(r.getContext().isContextLost())throw Error('Lost WebGL');return r.domElement.toDataURL().split(',')[1]
   }
 },sun)
 for(const [name,shot] of Object.entries(shots)){
   if(process.argv.length>2&&!process.argv.slice(2).includes(name))continue
   if(process.env.WALK){await page.evaluate(args=>window.draw(args),{shot,after:false}).then(png=>fs.writeFileSync('.work/'+name+'.png',Buffer.from(png,'base64')));continue}
   for(const after of name==='BShops'?[true]:[false,true]){
     const png=await page.evaluate(args=>window.draw(args),{shot,after})
     fs.writeFileSync('previews/'+(after?'':'Before-')+name+'.png',Buffer.from(png,'base64'))
   }
   console.log(name)
 }
 if(errors.length)throw Error(errors.join('\n'))
}finally{await b.close();server.close()}
