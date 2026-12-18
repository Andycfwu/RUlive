import * as T from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {campusLight,batchFacades} from '../../../../../master-round-5/review/campus.js'
const r=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true})
const scene=new T.Scene(),camera=new T.PerspectiveCamera(42,1.6,.14,2400)
r.setSize(1024,640)
scene.background=new T.Color(0xdce9f1)
scene.fog=new T.Fog(0xe0e9ec,460,1900)
scene.add(new T.HemisphereLight(0xe7f0ff,0xfff7eb,1.89))
const sun=new T.DirectionalLight(0xfff6e9,2.39)
sun.target.position.set(0,1,206)
sun.position.copy(new T.Vector3(5.17,126,143).applyAxisAngle(new T.Vector3(0,1,0),.36).normalize().multiplyScalar(610)).add(sun.target.position)
sun.castShadow=true;sun.shadow.mapSize.set(2048,2048)
Object.assign(sun.shadow.camera,{left:-396,right:396,top:360,bottom:-360,near:5,far:1240})
sun.shadow.camera.updateProjectionMatrix();sun.shadow.normalBias=.055;sun.shadow.bias=-.00021
r.shadowMap.enabled=true;r.shadowMap.type=T.PCFSoftShadowMap
scene.add(sun,sun.target)
const floor=new T.Mesh(new T.PlaneGeometry(4000,4000),new T.MeshStandardMaterial({color:0xeaeae6}))
floor.rotation.x=-Math.PI/2;floor.position.y=-15;scene.add(floor)
const loader=new GLTFLoader()
let root,alt,host
function prepare(o){
 o.traverse(n=>{
 if(!n.isMesh)return
 n.receiveShadow=true
 n.castShadow=!/^(Terrain|Streets|Paths)/.test(n.userData.name||n.name)
 if(n.material.transmission)n.material.transmission=0
 if(n.material.map)n.material.map.anisotropy=Math.min(4,r.capabilities.getMaxAnisotropy())
 if(n.material.name==='Paint'){n.material.polygonOffset=true;n.material.polygonOffsetFactor=-1;n.material.polygonOffsetUnits=-2}
 })
}
window.load=async (label)=>{
 if(!host){
 host=(await loader.loadAsync('host')).scene
 let nodes=host.children.filter(t=>t.name==='RUL_TILLETT')
 if(nodes.length!==1)throw Error("Host multiplicity")
 host.remove(nodes[0]);batchFacades(host);scene.add(host);prepare(host)
 }
 if(root)host.remove(root)
 root=(await loader.loadAsync(label)).scene.children[0];host.add(root);prepare(root)
 if(host.children.filter(t=>t.name==='RUL_TILLETT').length!==1)throw Error("Model multiplicity")
 campusLight(host)(true)
}
window.preview=async({eye,target,fov,study})=>{
 if(alt)scene.remove(alt)
 if(study){alt=(await loader.loadAsync(study)).scene;scene.add(alt);prepare(alt)}
 for(const tag of ['GroundReserve','Underside','WalkBrick','Metal','Signed','Waffle']){const node=root.getObjectByName('RUL_TILLETT_'+tag);if(node)node.visible=!study}
 camera.position.fromArray(eye);camera.lookAt(...target);camera.fov=fov;camera.updateProjectionMatrix()
 r.render(scene,camera)
 return r.domElement.toDataURL('image/jpeg',.95).split(',')[1]
}

window.setMatchedFrame=(width,height)=>{
 camera.aspect=width/height
 camera.updateProjectionMatrix()
 r.setSize(width,height)
}
