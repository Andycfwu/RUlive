import * as T from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { RoomEnvironment } from "three/examples/jsm/environments/RoomEnvironment.js";
const A = 0.81903635,
  B = 0.57374162;
function pos(x, y, h) {
  return new T.Vector3(
    197.249527 + A * x + B * y,
    h - 35,
    358.6853 + B * x - A * y,
  );
}
const r = new T.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
r.setSize(1024, 640);
r.shadowMap.enabled = true;
r.shadowMap.type = T.PCFSoftShadowMap;
const s = new T.Scene();
s.background = new T.Color(0xe0e8ec);
s.environment = new T.PMREMGenerator(r).fromScene(
  new RoomEnvironment(),
  0.05,
).texture;
s.environmentIntensity = 0.34;
const l = new T.DirectionalLight(0xfff2df, 2.05);
s.add(l, l.target, new T.HemisphereLight(0xf4fbff, 0xf3dfcb, 1.36));
l.castShadow = true;
l.shadow.mapSize.set(3072, 3072);
l.shadow.bias = -0.00008;
l.shadow.normalBias = 0.018;
Object.assign(l.shadow.camera, {
  left: -74,
  right: 74,
  top: 74,
  bottom: -74,
  near: 0.2,
  far: 275,
});
const shots = {
  Band: [[-8, -7, 38.1], [-6, -21.55, 40.32], 34],
  TowerDetail: [[-3, 5, 40], [5, 0, 42.13], 34],
  Glance: [[10, 4, 40.7], [5, 0, 42.3], 36],
  Soffit: [[-1.5, 2.8, 37.9], [8, -1, 39.7], 21],
  SoffitBack: [[17, 2.6, 37.96], [7, -1.4, 39.73], 21],
  Top: [[19, 0, 63], [7, -14, 54], 23],
  Central: [[14, -73, 62], [38, -43, 45], 27],
  Low: [[82, -52, 59], [56, -33, 45], 27],
  Recess: [[21, -1, 38], [21, -23, 40.5], 26],
  Steps: [[89, -10, 38], [72, -29, 40], 29],
  Detail: [[-0.8, 3, 37.95], [-0.9, 0, 37.8], 36],

  Towers: [[-9, 23, 38.05], [6, -3, 45.2], 27],
  Carr: [[-40, -36, 37.08], [-4, -29, 42.4], 23],
  UnderNW: [[-8, 5, 37.98], [0, -8, 40.4], 21],
  ReverseNW: [[-7, -24, 38.04], [0, -9, 40.1], 21],
  Circle: [[40, 14, 38], [22, -17, 42], 23],
  SE: [[113, -23, 38], [75, -37, 40], 24],
  Parking: [[9, -87, 37], [50, -61, 39], 30],
  ReverseSW: [[86, -78, 38], [48, -62, 39], 29],
  Junction: [[-32, 12, 68], [10, -22, 46], 28],
  Roof: [[47, -131, 129], [36, -31, 40], 33],
  Along: [[-2.8, -9, 38.05], [0.5, -17.5, 38.1], 24],
  Back: [[-4.2, -22, 38.04], [0.5, -16.7, 38.06], 24],
  UnderSW: [[35, -65, 37.13], [51, -63, 38.5], 22],
  BackSW: [[61, -65, 38.1], [46, -64, 38.85], 23],
  Door: [[-3, 6, 38], [0.25, 0, 37.94], 29],
  Sign: [[4.3, 6, 38], [0.3, 0, 38.9], 24],
};
const models = {};
window.load = async (tag, url) => {
  const g = (await new GLTFLoader().loadAsync(url)).scene;
  g.traverse((o) => {
    if (o.isMesh) {
      o.castShadow = tag != "ground";
      o.receiveShadow = true;
      o.material.shadowSide = T.DoubleSide;
    }
  });
  s.add(g);
  models[tag] = g;
};
window.render = (key, part, delta = 0) => {
  const [eye, target, lens] =
      part === "Enclosed" && key === "BackSW"
        ? [[66, -72, 38.11], [46, -65, 38.85], 23]
        : part === "Enclosed" && key === "UnderSW"
          ? [[30, -71, 37.13], [51, -65, 38.5], 22]
          : shots[key],
    solo = ["Door", "Sign", "Detail"].includes(key);
  for (let [n, g] of Object.entries(models))
    g.visible = solo
      ? n === (key === "Detail" ? "Door" : key)
      : ["main", part].includes(n) || (part === "Strip" && n === "Canopy");
  for (const key of ["GroundReserve", "Underside"]) {
    const partNode = models.main.getObjectByName("RUL_TILLETT_" + key);
    if (!partNode) throw Error(key);
    partNode.visible = part !== "Pocket";
  }
  const cam = new T.PerspectiveCamera(
    (360 / Math.PI) * Math.atan(11.5 / lens),
    1024 / 640,
    0.08,
    550,
  );
  cam.position.copy(pos(eye[0] + delta, eye[1], eye[2]));
  cam.lookAt(pos(...target));
  const aim = pos(...target);
  l.target.position.copy(aim);
  l.position
    .copy(aim)
    .add(
      pos(
        eye[0] < target[0] ? -64 : 60,
        eye[1] < target[1] ? -62 : 56,
        110,
      ).sub(pos(0, 0, 35)),
    );
  r.render(s, cam);
  return r.domElement.toDataURL("image/png").split(",")[1];
};
