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
const shots = {
  "InnerLead": {
    "eye": [
      65.87910605603271,
      1.8500000000000016,
      -29.766345264808372
    ],
    "target": [
      72.70935744084132,
      2.9999999999999996,
      -39.03067287237494
    ],
    "fov": 50.22966977228912,
    "glass": true
  },
  "OuterLead": {
    "eye": [
      88.28934470973442,
      2.3500000000000023,
      -59.337129892276984
    ],
    "target": [
      82.26614301070686,
      3.049999999999997,
      -51.16745784911445
    ],
    "fov": 50.22966977228912,
    "glass": true
  }
};
for (const [k, x, t, lens] of [
  ["InnerRun",[11,17,38.4],[11,39.16,38.5],24],
  ["CourtAngle",[-16,13.5,36.8],[9,39.16,40],27],
  ["Pier",[5,31,37.8],[8,39.16,38.68],28],
  ["Parking",[-9.5,94,37.2],[-9.5,54.65,43.1],17],
  ["Court",[-2,10.6,39.5],[-2,39.16,41.5],16],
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
      paving.visible = true;
      base.visible = !paving.visible;
      const shot = shots[name],
        aspect = innerWidth / innerHeight;
      const camera = new T.PerspectiveCamera(
        shot.fov ?? T.MathUtils.radToDeg(2 * Math.atan(18 / (shot.lens * aspect))),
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
    window.show("OuterLead");
  },
  (e) => console.error(e.message),
);
