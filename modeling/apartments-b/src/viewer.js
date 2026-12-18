import * as T from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { glazing } from "./reflections.js";
const angle = (36.4 * Math.PI) / 180,
  c = Math.cos(angle),
  s = Math.sin(angle);
const local = (x, y, z) => new T.Vector3(65 + c * x + s * y, z - 35, 4 + s * x - c * y);
const scene = new T.Scene();
const renderer = new T.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setSize(innerWidth, innerHeight);
document.body.append(renderer.domElement);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = T.PCFSoftShadowMap;
scene.background = new T.Color(0xdce6ec);
const sun = new T.DirectionalLight(0xfff0dd, 2.54);
sun.target.position.copy(local(0, 0, 38));
sun.position
  .copy(sun.target.position)
  .add(new T.Vector3(...json.sun).applyAxisAngle(new T.Vector3(0, 1, 0), 0.36));
sun.castShadow = true;
Object.assign(sun.shadow.camera, { top: 76, bottom: -76, left: -85, right: 85, near: 15, far: 490 });
sun.shadow.mapSize.set(2048, 2048);
sun.shadow.normalBias = 0.021;
sun.shadow.bias = -0.00005;
sun.shadow.autoUpdate = false;
sun.shadow.needsUpdate = true;
scene.add(sun, sun.target, new T.HemisphereLight(0xe9f1ff, 0xffedd7, 1.93));
// A neutral display stand follows the street slope. Never exported.
const profile = [
  [-180, 34.7],
  [-52, 34.949],
  [-24, 35.105],
  [-13, 35.155],
  [-8.65, 35.187],
  [-3, 35.16],
  [7, 35.392],
  [17, 35.768],
  [32, 36.32],
  [41, 36.503],
  [51, 36.714],
  [200, 36.74],
];
const points = [];
for (let i = 1; i < profile.length; i++) {
  const a = profile[i - 1],
    b = profile[i];
  for (const [v, y] of [
    [a, -150],
    [b, -150],
    [b, 185],
    [b, 185],
    [a, 185],
    [a, -150],
  ]) {
    points.push(local(v[0], y, v[1]));
  }
}
const base = new T.Mesh(
  new T.BufferGeometry().setFromPoints(points),
  new T.MeshStandardMaterial({ color: 0xe4e1dc, side: T.DoubleSide, flatShading: true }),
);
base.geometry.computeVertexNormals();
base.receiveShadow = true;
scene.add(base);
// Check the lip against a temporary copy of the exact reference triangles.
// No pavement data is saved in the asset or in the delivered HTML.
const paving = new T.Mesh(
  new T.BufferGeometry().setFromPoints(walk.map((p) => local(...p))),
  base.material,
);
paving.geometry.computeVertexNormals();
paving.receiveShadow = true;
scene.add(paving);
const shots = { ...json.shots };
for (const [k, x, t, lens] of [
  ["Audit", [-8.65, -7.1, 36.15], [-8.65, -4.7, 35.56], 25],
  ["Low", [-8.4, -6.43, 35.383], [-8.65, -4.75, 35.336], 24],
  ["Coffee", [-45.61, -6.38, 35.22], [-45.86, -4.7, 35.17], 24],
  ["Yogurt", [-32.42, -6.42, 35.26], [-32.67, -4.74, 35.21], 24],
  ["Metal", [13.74, -7.9, 47.6], [6.3, -4.65, 47.62], 36],
  ["Door", [-15.1, -12.2, 36.78], [-8.49, -4.65, 37.49], 33],
  ["Shops", [-18.2, -15.9, 36.69], [-34.2, -4.62, 37.5], 28],
  ["Reverse", [78, 139, 69], [1, 38, 46], 29],
  ["Passage", [75, 31, 38.28], [50, 31, 41.8], 29],
  ["Bay", [14, -13, 48], [7, -4.8, 47.7], 36],
  ["PlanView", [67, -99, 126], [0, 22, 39], 32],
  ["Threshold", [-9.1, -10, 36.8], [-8.65, -4.6, 37.13], 28],
  ["Raking", [-13.75, -8.6, 36.75], [-6, -4.6, 37.35], 21],
])
  shots[k] = { eye: local(...x).toArray(), target: local(...t).toArray(), lens };
const buf = Uint8Array.from(atob(bytes), (c) => c.charCodeAt(0));
new GLTFLoader().parse(
  buf.buffer,
  "",
  (g) => {
    const model = g.scene;
    model.traverse((o) => {
      if (!o.isMesh) return;
      const m = o.material;
      m.flatShading = true;
      if (m.map) m.map.anisotropy = 8;
      if (m.normalMap) m.normalMap.anisotropy = 8;
      if (m.roughnessMap) m.roughnessMap.anisotropy = 8;
      o.castShadow = o.receiveShadow = true;
      m.shadowSide = T.BackSide;
    });
    scene.add(model);
    const mirrors = glazing(renderer, model, local);
    window.show = (name, near = 0.16, offset = 0) => {
      paving.visible = walk.length > 0 && ["Low", "Coffee", "Yogurt", "Audit"].includes(name);
      base.visible = !paving.visible;
      const shot = shots[name],
        aspect = innerWidth / innerHeight;
      const camera = new T.PerspectiveCamera(
        T.MathUtils.radToDeg(2 * Math.atan(18 / (shot.lens * aspect))),
        aspect,
        near,
        2200,
      );
      camera.position.fromArray(shot.eye).add(new T.Vector3(c * offset, 0, s * offset));
      camera.lookAt(new T.Vector3(...shot.target));
      camera.updateMatrixWorld();
      mirrors(camera, true);
      renderer.render(scene, camera);
      if (renderer.getContext().getError() !== 0) throw Error("WebGL error");
      return renderer.domElement.toDataURL("image/png");
    };
    window.show("Entry");
  },
  (e) => console.error(e.message),
);
