import * as T from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";

const renderer = new T.WebGLRenderer({
  antialias: true,
  preserveDrawingBuffer: true,
});
document.body.style.margin = "0";
document.body.appendChild(renderer.domElement);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = T.PCFSoftShadowMap;
const scene = new T.Scene(),
  camera = new T.PerspectiveCamera(27, 1, 0.1, 130);
const controls = new OrbitControls(camera, renderer.domElement);
controls.target.set(0, 1.49, 0);
controls.maxPolarAngle = 1.565;
controls.minDistance = 4;
controls.maxDistance = 40;
scene.background = new T.Color(0xe2e8ee);
const floor = new T.Mesh(
  new T.PlaneGeometry(100, 100),
  new T.ShadowMaterial({ opacity: 0.21 }),
);
floor.rotation.x = -Math.PI / 2;
floor.receiveShadow = true;
scene.add(floor);
const light = new T.DirectionalLight(0xfff9ee, 2.02);
light.castShadow = true;
light.shadow.mapSize.set(2048, 2048);
light.shadow.normalBias = 0.013;
Object.assign(light.shadow.camera, {
  left: -9,
  right: 9,
  top: 9,
  bottom: -9,
  near: 0.1,
  far: 50,
});
scene.add(light, new T.HemisphereLight(0xf5faff, 0xd3dce9, 2.14));
const draw = () => renderer.render(scene, camera);
controls.addEventListener("change", draw);
function size() {
  renderer.setSize(innerWidth, innerHeight);
  camera.aspect = innerWidth / innerHeight;
  camera.fov = Math.max(
    27,
    (2 * Math.atan(0.419 / camera.aspect) * 180) / Math.PI,
  );
  camera.updateProjectionMatrix();
  draw();
}
window.addEventListener("resize", size);
window.view = (x, y, z) => {
  camera.position.set(x, y, z);
  light.position.set(Math.sign(x) * 8, 14, Math.sign(z) * 6);
  controls.update();
  draw();
};
let previous;
export function show(asset) {
  if (previous) {
    scene.remove(previous);
    const dispose = new Set();
    previous.traverse((m) => {
      if (!m.isMesh) return;
      dispose.add(m.geometry);
      dispose.add(m.material);
      if (m.material.map) dispose.add(m.material.map);
    });
    for (const resource of dispose) resource.dispose();
  }
  previous = asset;
  asset.traverse((m) => {
    if (m.isMesh) {
      m.castShadow = true;
      m.receiveShadow = true;
      if (m.material.map) m.material.map.anisotropy = 8;
    }
  });
  scene.add(asset);
  size();
  window.view(-12, 5, -13);
  const bus = asset.getObjectByName("Coachwork").parent;
  window.stats = {
    names: bus.children.map((c) => c.name),
    metadata: bus.userData,
    wheels: bus.children.slice(2).map((w) => ({
      z: w.position.z,
      y: new T.Box3().setFromObject(w).min.y,
    })),
    width: bus.getObjectByName("Coachwork").material.map.image.width,
  };
  const b = new T.Box3().setFromObject(asset);
  window.stats.bounds = [b.min.toArray(), b.max.toArray()];
}
if (window.asset) {
  const { scene: asset } = await new GLTFLoader().parseAsync(
    Uint8Array.from(atob(window.asset), (c) => c.charCodeAt(0)).buffer,
    "",
  );
  show(asset);
}
