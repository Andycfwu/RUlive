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
// Neutral display of the measured master triangles. Display only.
const paving = new T.Mesh(
  new T.BufferGeometry().setFromPoints(walk.map((p) => local(...p))),
  new T.MeshStandardMaterial({ color: 0xd6d2c9, side: T.DoubleSide, flatShading: true }),
);
paving.geometry.computeVertexNormals();
paving.receiveShadow = true;
scene.add(paving);
const shots = json.shots;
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
    window.show("Axis");
  },
  (e) => console.error(e.message),
);
