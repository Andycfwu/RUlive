// Offline private scene. Read light and camera setup directly from expanded viewer during build.
async function compose(){
 const loader=new GLTFLoader()
 const models=await Promise.all(FILES.map(x=>loader.loadAsync(x)))
 const model=models[0].scene
 const count=name=>model.children.filter(n=>n.name===name).length
 function check(x){if(!x)throw Error("Assembly check failed "+model.children.map(o=>o.name).join('/'))}
 check(count('RUL_DIN')===1&&count('RUL_BRIDGE')===0&&count('RUL_LSC')===1)

 for(const {scene:g} of models.slice(1)){
  const n=g.children[0]
  check(g.children.length===1&&n.matrix.equals(new T.Matrix4()))
  const old=model.getObjectByName(n.name)
  if(old){n.userData=old.userData;model.remove(old)}
  model.add(n)
 }
 check(count('RUL_LSC')===1&&count('RUL_DIN')===1&&!count('RUL_BRIDGE'))
 scene.add(model)
 // FIT_LIGHT
 // Private lawn mask through projected study perimeter. Original triangles stay untouched.
 if(FILES.length===3){
  r.localClippingEnabled=true
  const c=Math.cos(Math.PI/5),s=Math.sin(Math.PI/5)
  const planes=[]
  for(const [x,y,q,b,e] of [[c,s,-1,-1.08+.59,-1.08-4.24],[s,-c,-1,42.28-4.91,42.28-12.81]]){
    const o=x*29.32706944+y*217.62807059
    planes.push(new T.Plane(new T.Vector3(x,0,y),-b-o),new T.Plane(new T.Vector3(-x,0,-y),e+o))
  }
  model.traverse(n=>{if(n.isMesh&&(n.userData.name||n.name).startsWith('Terrain')){
    n.material=n.material.clone();n.material.clippingPlanes=planes;n.material.clipIntersection=true
  }})
 }
 const hemi=scene.children.find(n=>n.isHemisphereLight)
 const lamps=LAMPS.map(pos=>{let n=new T.PointLight(0xffd598,0,7,2);n.position.fromArray(pos);scene.add(n);return n})
 r.setPixelRatio(1);r.setSize(1024,640)
 camera.aspect=1.6
 sun.shadow.needsUpdate=true
 window.probe=([id,view])=>{
  let evening=id.includes('evening')
  hemi.intensity=evening?.29:1.89;sun.intensity=evening?.055:2.39
  scene.background.setHex(evening?0x0c1323:0xdce9f1)
  lamps.forEach(o=>o.intensity=evening?4.5:0)
  camera.position.fromArray(view.eye);camera.fov=view.fov;camera.lookAt(...view.target)
  camera.updateProjectionMatrix()
  r.render(scene,camera)
  return {eye:camera.position.toArray(),target:view.target,fov:camera.fov,mainPassTriangles:r.info.render.triangles}
 }
 canvas.dataset.camera='Campus'
}
compose().catch(e=>{document.title=e.message;throw e})
