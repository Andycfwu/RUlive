import * as T from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";
const rad = (36.4 * Math.PI) / 180,
  c = Math.cos(rad),
  s = Math.sin(rad);
function pos(x, y, z) {
  return new T.Vector3(65 + c * x + s * y, z - 35, 4 + s * x - c * y);
}
const scene = new T.Scene(),
  r = new T.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
r.setSize(1440, 904);
document.body.style.margin = 0;
document.body.appendChild(r.domElement);
scene.background = new T.Color(0xc9dce8);
scene.environment = new T.PMREMGenerator(r).fromScene(
    new RoomEnvironment(),
    0.04,
  ).texture;
scene.environmentIntensity = 0.35;
const sun = new T.DirectionalLight(0xfff0d9, 1.75);
sun.position.set(-79, 76, -12);
scene.add(sun, new T.HemisphereLight(0xf1f7ff, 0xe1cfc0, 1.34));
r.shadowMap.enabled = true;
r.shadowMap.type = T.PCFSoftShadowMap;
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
sun.target.position.copy(pos(135, 22, 44));
sun.position.add(sun.target.position);
scene.add(sun.target);
Object.assign(sun.shadow.camera, {
  left: -74,
  right: 74,
  bottom: -76,
  top: 76,
  near: 5,
  far: 210,
});
sun.shadow.camera.updateProjectionMatrix();
sun.shadow.normalBias = 0.034;
sun.shadow.bias = -0.00005;
const shots = {
 Garden:[[55.15,23.25,38.98],[86,23.25,38.98],16.35],
 Greenway:[[55,25,39],[86,25,44],18],
 Entry:[[74,29,38.3],[86,36,40.9],26],
 Inside:[[88,33.6,38.2],[99,32,38.7],22],
 Turn:[[82,32.7,38.22],[90,37,38.82],25],
 Court:[[134,32,39],[98,26,42],34],
 Opposite:[[101.8,34,38.2],[87,32.45,38.7],23],
 Street:[[67,-29,39.3],[111,-5,45.4],31],
 Rear:[[202,92,72],[138,28,49],29],
 North:[[148,92,40],[148,54,46],17],
 East:[[215,24,39],[181,24,46],17]
};
const loader=new GLTFLoader();
window.start=async block=>{
 const old=(await loader.loadAsync("old.glb")).scene;
 const hidden=[];
 let found=false;
 old.traverse(o=>{
  if(o.name==="RUL_C"){found=true;o.visible=false}
  if(["Trees","Trees review","Furniture","Bridge"].includes(o.userData.layer)) hidden.push(o)
  if(o.isMesh){o.receiveShadow=true}
 })
 if(!found)throw Error("Missing Round 2 C");
 scene.add(old);
 const asset=(await loader.loadAsync(block?"first.glb":"model.glb")).scene;
 asset.traverse(o=>{if(o.isMesh){o.castShadow=o.receiveShadow=true;o.material.shadowSide=T.DoubleSide}});
 scene.add(asset);
 window.draw=(key,_,frame)=>{
  const [eye,goal,lens]=shots[key];
  const clean=["Garden","Court","Turn","North","East"].includes(key);
  hidden.forEach(o=>o.visible=!clean);
  const w=key==="Garden"?2000:1440,h=key==="Garden"?896:904;
  r.setSize(w,h);
  const cam=new T.PerspectiveCamera(360/Math.PI*Math.atan(18*h/lens/w),w/h,.15,1200);
  cam.position.copy(pos(...eye));cam.lookAt(pos(...goal));
  if(window.moving){
    const t=frame/47;
    cam.position.copy(pos(82+8*t,33.6+.55*t,38.18+.025*t));
    cam.lookAt(pos(86.8+9*t,37.1-.9*t,38.95));
  }
  if(key==="Garden")cam.setViewOffset(w,h,0,-103,w,h);
  r.render(scene,cam);
  r.shadowMap.autoUpdate=false;
  return window.moving?r.domElement.toDataURL("image/jpeg",.96):r.domElement.toDataURL()
 }
 return window.moving?["Turn"]:Object.keys(shots)
}
