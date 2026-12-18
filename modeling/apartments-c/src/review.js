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
if (!window.moving)
  scene.environment = new T.PMREMGenerator(r).fromScene(
    new RoomEnvironment(),
    0.04,
  ).texture;
scene.environmentIntensity = 0.27;
const sun = new T.DirectionalLight(0xfff0d9, 1.75);
sun.position.set(-35, 92, 43);
scene.add(sun, new T.HemisphereLight(0xf1f7ff, 0xe1cfc0, 1.05));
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
  Access: [[159, 17, 38.9], [165, 10, 39], 29],
  Inside: [[88, 33.6, 38.2], [99, 32, 38.7], 22],
  Greenway: [[55, 25, 39], [86, 25, 44], 18],
  Door: [[81.6, 39.8, 38.1], [86.2, 41.7, 38.25], 23],
  Street: [[67, -29, 39.3], [111, -5, 45.4], 31],
  CourtC: [[99.54, 12.1, 40.48], [107.8, 22.4, 37.65], 22],
  LawnC: [[160.9, 16.7, 55], [129, 24, 37.6], 24],
  CourtWest: [[134, 32, 39], [98, 26, 42], 34],
  Entry: [[74, 29, 38.3], [86, 36, 40.9], 26],
  Reverse: [[202, 92, 72], [138, 28, 49], 29],
  Front: [[134, -87, 57], [138, 2, 47], 27],
  Portal: [[146, -19, 39.1], [155, -3, 42], 25],
  Detail: [[133, -12, 48], [129, -5, 47], 32],
};
const loader = new GLTFLoader();
window.start = async (block, motion) => {
  if (motion) {
    r.setSize(800, 500);
    r.shadowMap.enabled = false;
  }

  const old = (await loader.loadAsync("old.glb")).scene;
  scene.add(old);
  let before = [];
  old.traverse((o) => {
    if (o.isMesh) {
      o.castShadow = o.receiveShadow = true;
      o.material.shadowSide = T.DoubleSide;
    }

    let l = o.userData.layer;
    if (
      l === "Footprints" ||
      (motion && l && !["Paths", "Terrain", "Facade C"].includes(l))
    )
      o.visible = false;
    if (
      l === "Mass C" ||
      (l === "Facade C" && !o.name.includes("Passage_floor"))
    )
      before.push(o);
  });
  console.log(before.map((o) => o.name).join(","));
  if (before.length !== 17) throw Error("Missing baseline");
  let asset;
  {
    asset = (await loader.loadAsync(block ? "first.glb" : "model.glb")).scene;
    asset.traverse((o) => {
      if (o.isMesh) {
        o.castShadow = o.receiveShadow = true;
        o.material.shadowSide = T.DoubleSide;
      }
    });
    scene.add(asset);
  }
  window.draw = (key, next, step) => {
    before.forEach((o) => (o.visible = !next));
    if (asset) asset.visible = next;
    let [eye, goal, lens] = shots[key];
    const aspect = motion ? 1.6 : 1440 / 904;
    if (motion) {
      const t = step / 23;
      if (key === "Door") {
        eye = [83.4 + 0.45 * t, 39.9 + 3.35 * t, 37.9 - 0.83 * t];
        goal = [86.15, 41.78, 37.74 - 0.75 * t];
        lens = 26;
      }
      if (key === "Access") {
        eye = [160.92 + 3.75 * t, 13.2 - 0.36 * t, 38.38 - 0.78 * t];
        goal = [162.75, 10.36, 38.12 - 0.7 * t];
        lens = 27;
      }
      if (key === "Detail") {
        eye = [131.83 - 3.92 * t, -9.64, 46.94 + 0.42 * t];
        goal = [129.48, -6.33, 46.7];
        lens = 29;
      }
      if (key === "Inside") {
        eye = [87.4 + 6 * t, 32.25 + 0.9 * t, 38.16];
        goal = [95, 33.55, 40.15];
        lens = 22;
      }
    }
    const cam = new T.PerspectiveCamera(
      (360 / Math.PI) * Math.atan(18 / lens / aspect),
      aspect,
      0.15,
      1200,
    );
    cam.position.copy(pos(...eye));
    cam.lookAt(pos(...goal));
    r.render(scene, cam);
    r.shadowMap.autoUpdate = false;
    return r.domElement.toDataURL(motion ? "image/jpeg" : "image/png", 0.96);
  };
  return Object.keys(shots);
};
