import { batchFacades, campusLight } from "./campus.js";
import { glazing } from "./reflections.js";
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import views from "../assets/views.json";

const $ = (id) => document.getElementById(id);
const vec = (xyz) => new THREE.Vector3(...xyz);
const canvas = $("scene");
const labels = {
  Campus: "Campus",
  Tower: "Apartments A",
  Corner: "Apartments B",
  FrontC: "Apartments C",
  Center: "Student Center",
  Crossing: "Crossing doors",
  Balcony: "Lawn balcony",
  Bend: "Corner shades",
  ParkingB: "B parking entry",
  InnerB: "B court entry",
  OuterB: "B rear wing",
  LinkB: "B passage",
  Market: "A storefronts",
  GardenC: "C garden",
  Site: "Plan view",
  Apron: "Clock steps",
  WalkA: "A passage",
  Entrance: "Red canopy",
  Forecourt: "South plaza",
  CourtC: "Courtyard C",
  Street: "Street view",
  Brick: "Windows",
  Patina: "Copper",
  CourtWall: "Court wall",
  Plaza: "Plaza",
  Cinema: "Cinema",
  Shelter: "Bus shelter",
  Garden: "Garden",
  Overview: "Plaza aerial",
  CourtB: "Courtyard B",
};
const ids = Object.keys(labels);
const shortcuts = ["a","2","0","f","l","x","y","z","u","i","o","v","h","g","7","e","p","j","k","9","s","b","c","w","1","3","4","5","6","8"];
const finishes = [];
const studyMaterials = new Map();
const clay = new THREE.MeshStandardMaterial({color:0xdedbd1,flatShading:true});
const buildings = ["A","B","C","LSC"];
const inputs = [...buildings,"features", "trees", "review", "street", "gis"];
const reduceMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;
const scene = new THREE.Scene();
const perspective = new THREE.PerspectiveCamera(40, 1, 0.16, 2200);
const plan = new THREE.OrthographicCamera(-230, 230, 145, -145, 0.1, 1250);
let camera = perspective,
  renderer,
  controls,
  frame,
  flight,
  current = "Campus",
  mode = "study";
let shadowLight, reflections, setGlass;
let dragging=false;
function pixelRatio(moving) {
  const density=Math.min(window.devicePixelRatio||1,1.8);
  return moving ? Math.min(density*.73,1.1) : density;
}
const items = [];
const thumb = THUMBNAILS;
const path = new THREE.Raycaster();
const focusPoint = new THREE.Vector2();

function light() {
  scene.background = new THREE.Color(0xdce9f1);
  scene.fog = new THREE.Fog(0xe0e9ec, 365, 1750);
  scene.add(new THREE.HemisphereLight(0xe7f0ff, 0xfff7eb, 1.89));
  shadowLight = new THREE.DirectionalLight(0xfff6e9, 2.39);
  shadowLight.target.position.set(53, 4, 69);
  shadowLight.position
    .copy(
      vec(views.sun)
        .applyAxisAngle(new THREE.Vector3(0, 1, 0), 0.36)
        .normalize()
        .multiplyScalar(435),
    )
    .add(shadowLight.target.position);
  shadowLight.castShadow = true;
  const size = Math.min(renderer.capabilities.maxTextureSize, 2048);
  shadowLight.shadow.mapSize.set(size, size);
  Object.assign(shadowLight.shadow.camera, {
    left: -310,
    right: 310,
    top: 285,
    bottom: -285,
    near: 70,
    far: 840,
  });
  shadowLight.shadow.camera.updateProjectionMatrix();
  shadowLight.shadow.normalBias = 0.035;
  shadowLight.shadow.bias = -0.00026;
  shadowLight.shadow.autoUpdate = false;
  scene.add(shadowLight, shadowLight.target);
  const ground = new THREE.Mesh(
    new THREE.PlaneGeometry(3200, 3200),
    new THREE.MeshStandardMaterial({ color: 0xe5e4df }),
  );
  ground.rotation.x = -Math.PI / 2;
  ground.position.y = -5.85;
  ground.receiveShadow = true;
  scene.add(ground);
}

function schedule() {
  if (!frame) frame = requestAnimationFrame(draw);
}
function draw(now) {
  frame = 0;
  if (flight) {
    const t = THREE.MathUtils.clamp((now - flight.start) / flight.duration, 0, 1);
    const u = t * t * (3 - 2 * t);
    camera.position.lerpVectors(flight.from, flight.to, u);
    camera.position.y += flight.lift * Math.sin(u * Math.PI);
    controls.target.lerpVectors(flight.prev, flight.next, u);
    camera.fov = THREE.MathUtils.lerp(flight.fov, flight.endFov, u);
    camera.updateProjectionMatrix();
    controls.update();
    if (t < 1) schedule();
    else flight = null;
  }
  $("needle").style.transform = "rotate(" + controls.getAzimuthalAngle() + "rad)";
  // Keep native review resolution when stationary, including after a cancelled flight.
  const moving=Boolean(dragging || flight);
  const ratio=pixelRatio(moving);
  if(renderer.getPixelRatio()!==ratio) renderer.setPixelRatio(ratio);
  reflections(camera, mode === "study" && $("B").checked && $("reflections").checked,moving);
  renderer.render(scene, camera);
  positionLabels();
  if (!flight) canvas.dataset.camera = current;
  if (!canvas.dataset.ready) canvas.dataset.ready = "true";
  $("loading").hidden = true;
}
function installControls() {
  dragging=false;
  controls?.dispose();
  controls = new OrbitControls(camera, canvas);
  controls.enableRotate = camera !== plan;
  if (camera === plan) {
    controls.mouseButtons.LEFT = THREE.MOUSE.PAN;
    controls.touches.ONE = THREE.TOUCH.PAN;
  }
  controls.screenSpacePanning = camera === plan;
  controls.minDistance = 1.35;
  controls.maxDistance = 680;
  controls.minZoom = 0.72;
  controls.maxZoom = 35;
  controls.maxPolarAngle = Math.PI * 0.575;
  controls.rotateSpeed = 0.65;
  controls.zoomSpeed = 1.15;
  controls.addEventListener("change", schedule);
  controls.addEventListener("end", () => {
    dragging=false;
    schedule();
  });
  controls.addEventListener("start", () => {
    dragging=true;
    flight = null;
    closePanels();
  });
}
function setResolution() {
  renderer.setPixelRatio(pixelRatio(false));
  renderer.setSize(innerWidth, innerHeight, false);
  perspective.aspect = innerWidth / innerHeight;
  const span = Math.max(590, 510 / perspective.aspect);
  plan.top = span / 2;
  plan.bottom = -span / 2;
  plan.right = (span * perspective.aspect) / 2;
  plan.left = -plan.right;
  plan.updateProjectionMatrix();
  perspective.fov = fovFor(current);
  perspective.updateProjectionMatrix();
  flight = null;
  schedule();
}
function streetPoint(u, v, height) {
  const angle = (36.4 * Math.PI) / 180,
    c = Math.cos(angle),
    s = Math.sin(angle);
  return new THREE.Vector3(65 + u * c + v * s, height - 35, 4 + u * s - v * c);
}
function fovFor(key) {
  const ratio = THREE.MathUtils.clamp(perspective.aspect, 1.18, 1.62);
  if (key === "Campus" && perspective.aspect < .75) return 76;
  if (perspective.aspect < .75 && ["Crossing","Balcony","Bend","Center","FrontC","Entrance","Forecourt","WalkA","Apron","InnerB","ParkingB","GardenC","Market","OuterB"].includes(key)) return 68;
  if (views.shots[key].fov) return views.shots[key].fov;
  const lens = perspective.aspect < 0.75 && key.startsWith("Court") ? 19.5 : views.shots[key].lens;
  return THREE.MathUtils.radToDeg(2 * Math.atan(18 / (lens * ratio)));
}
function positionLabels() {
  const labels = $("labels");
  labels.hidden = current !== "Site" || !$("names").checked;
  if (labels.hidden) return;
  for (const item of labels.children) {
    const at = vec(views.anchors[item.dataset.id]).project(camera);
    item.hidden = Math.abs(at.x) > 1 || Math.abs(at.y) > 1;
    item.style.left = (at.x + 1) * 50 + "%";
    item.style.top = (1 - at.y) * 50 + "%";
  }
}
function view(key, animate = true) {
  if (key !== "Site" && $("gis").checked) {
    $("gis").checked = false;
    refresh();
  }
  const owner = {LinkB:"B",ParkingB:"B",OuterB:"B",InnerB:"B",Market:"A",GardenC:"C",Tower:"A",Apron:"A",WalkA:"A",FrontC:"C",CourtC:"C",
    Corner:"B",Street:"B",Cinema:"B",Patina:"B",CourtWall:"B",CourtB:"B",Brick:"B",
    Crossing:"LSC",Balcony:"LSC",Bend:"LSC",Entrance:"LSC",Center:"LSC",Forecourt:"LSC"}[key];
  if(owner && !$(owner).checked){ $(owner).checked=true; refresh(); }
  delete canvas.dataset.focus;
  const last = current;
  current = key;
  const shot = views.shots[key],
    isPlan = key === "Site";
  const next = isPlan ? plan : perspective;
  flight = null;
  if (next !== camera) {
    camera = next;
    installControls();
  }
  const dest = vec(shot.eye),
    goal = vec(shot.target);
  if (!isPlan && perspective.aspect < 1.08) {
    const factor =
      ["Overview","Campus","Center"].includes(key)
        ? 1.08 / perspective.aspect
        : ["Tower", "Cinema", "Shelter", "Garden"].includes(key)
          ? 1.11
          : 1.19;
    if (key === "Campus" && perspective.aspect < .75) {
      dest.set(-461,424,207);
      goal.set(48,0,79);
      dest.sub(goal).multiplyScalar(Math.max(1,.46/perspective.aspect)).add(goal);
    } else if (["Crossing","Balcony","Bend"].includes(key)) {
      // Keep both banks and the balcony ends visible in portrait without lowering the eye into the terrain.
      const eyeHeight=dest.y;
      const width={Crossing:.93,Balcony:.98,Bend:.73}[key];
      dest.sub(goal).multiplyScalar(Math.max(1,width/perspective.aspect)).add(goal);
      dest.y=eyeHeight;
    } else if (key === "LinkB") {
      dest.copy(streetPoint(-19.14,-8.95,36.88));
    } else if (key === "GardenC") {
      dest.copy(streetPoint(63.5,30.5,38.61));
      goal.copy(streetPoint(86,31.8,40.53));
    } else if (key === "Market") {
      dest.copy(streetPoint(-104.45,-22.2,36.75));
      goal.copy(streetPoint(-114.4,-22.1,37.15));
    } else if (key === "Apron") {
      dest.copy(streetPoint(-101,-75,37.65));
      goal.copy(streetPoint(-111,-82,36.85));
    } else if (key === "Center") {
      // Stay inside the double row of crowns on the oblique street view.
      dest.sub(goal).multiplyScalar(1.09).add(goal);
    } else if (key === "Corner") {
      dest.copy(streetPoint(66, -23, 43));
      goal.copy(streetPoint(47, -4, 44.9));
    } else if (key === "Street") {
      dest.copy(streetPoint(63, -34, 38.3));
      goal.copy(streetPoint(43.8, -4.6, 43.2));
    } else if (key === "Brick") {
      dest.copy(streetPoint(14.1, -15.25, 47.2));
      goal.copy(streetPoint(7.19, -4.92, 47.67));
    } else if (key === "Patina") {
      dest.copy(streetPoint(76.1, 33.4, 42));
      goal.copy(streetPoint(50.5, 33.4, 43.3));
    } else if (key === "FrontC") {
      dest.copy(streetPoint(58,-34,41));
      goal.copy(streetPoint(95,-3,44.8));
    } else if (key === "CourtC") {
      // Portrait sightline along the terrace, clear of the two nearest canopies.
      dest.copy(streetPoint(98, 29.5, 38.65));
      goal.copy(streetPoint(103, 21.2, 37.75));
    } else if (key === "CourtB") {
      dest.copy(streetPoint(15.7, 29.5, 41.5));
      goal.copy(streetPoint(31.8, 20.15, 37.26));
    } else dest.sub(goal).multiplyScalar(factor).add(goal);
    if (key === "Plaza") {
      dest.y += 52;
      goal.x -= 6;
      dest.x -= 6;
      dest
        .sub(goal)
        .multiplyScalar(Math.max(1, 0.61 / perspective.aspect))
        .add(goal);
    }
  }
  const endFov = fovFor(key);
  if (isPlan || last === "Site" || !animate || reduceMotion) {
    camera.zoom = 1;
    camera.position.copy(dest);
    controls.target.copy(goal);
    if (!isPlan) camera.fov = endFov;
    camera.updateProjectionMatrix();
    controls.update();
  } else {
    const distance = camera.position.distanceTo(dest);
    flight = {
      start: performance.now(),
      duration: Math.min(880, 430 + distance * 1.6),
      from: camera.position.clone(),
      to: dest,
      prev: controls.target.clone(),
      next: goal,
      fov: camera.fov,
      endFov,
      lift: Math.min(47, distance * 0.33),
    };
  }
  for (const b of $("shots").children) {
    const active = b.dataset.key === key;
    b.setAttribute("aria-pressed", active);
    if (active)
      b.scrollIntoView({
        block: "nearest",
        inline: "nearest",
        behavior: reduceMotion ? "auto" : "smooth",
      });
  }
  schedule();
}
function zoom(factor) {
  flight = null;
  if (camera === plan) {
    camera.zoom = THREE.MathUtils.clamp(camera.zoom * factor, controls.minZoom, controls.maxZoom);
    camera.updateProjectionMatrix();
  } else {
    camera.position.sub(controls.target).divideScalar(factor).add(controls.target);
  }
  controls.update();
  schedule();
}
function refresh() {
  setGlass(mode === "study" && $("glass").checked);
  for (const { mesh, plain, surface } of finishes) {
    mesh.material = mode === "study" && $("finishes").checked ? surface : plain;
  }
  for (const item of items) {
    const group = item.userData.layer;
    if (group === "Building") item.visible = mode !== "ground" && $(item.userData.building).checked;
    else if (group === "Footprints") item.visible = $("gis").checked;
    else if (group.startsWith("Mass")) item.visible = mode !== "ground";
    else if (group.startsWith("Facade")) item.visible = mode !== "ground";
    else if (group === "Trees") item.visible = $("trees").checked;
    else if (group === "Trees review") item.visible = $("review").checked;
    else if (group === "Furniture") item.visible = $("street").checked;
    else if (group === "Bridge" || group === "Shelter") item.visible = $("features").checked;
  }
  for (const [mesh,original] of studyMaterials) {
    if (mode === "mass") mesh.material = clay;
    else if (mesh.material === clay) mesh.material = original;
  }
  for (const b of $("modes").children) b.setAttribute("aria-pressed", b.dataset.mode === mode);
  $("note").textContent = $("gis").checked
    ? "Red shows the Rutgers outlines. At A, the mapped apron extends beyond the elevated walls."
    : "Use the plan view to compare the original footprints with the modeled buildings.";
  shadowLight.shadow.needsUpdate = true;
  canvas.dataset.mode = mode;
  schedule();
}
function detail(next, move = true) {
  mode = next;
  $("glass").checked = next === "study";
  $("reflections").checked = next === "study";
  $("finishes").checked = next === "study";
  for (const id of inputs) $(id).checked = buildings.includes(id) || next === "study" && !["review", "gis"].includes(id);
  if (move) view(next === "ground" ? "Site" : "Campus");
  refresh();
}
const panelMap = { layers: "panel", help: "guide" };
function closePanels() {
  for (const [trigger, id] of Object.entries(panelMap)) {
    $(id).hidden = true;
    $(trigger).setAttribute("aria-expanded", "false");
  }
}
function ui() {
  $("finishes").onchange = () => {
    if (mode !== "study" && $("finishes").checked) detail("study", false);
    refresh();
  };
  $("glass").onchange = () => {
    if (mode !== "study" && $("glass").checked) detail("study",false);
    refresh();
  };
  $("names").onchange = schedule;
  $("reflections").onchange = () => {
    if (mode !== "study" && $("reflections").checked) detail("study", false);
    schedule();
  };
  for (const id of Object.keys(views.anchors)) {
    const building = id.length === 1;
    const court = id === "B" || id === "C";
    const label = document.createElement(id === "D" ? "span" : "button");
    label.dataset.id = id;
    if (building) {
      label.textContent = id;
      if (court || id === "A") {
        label.className = "court-link";
        label.setAttribute("aria-label", court ? "Open courtyard " + id : "Open Apartments A steps");
        label.onclick = () => {
          closePanels();
          if (mode !== "study") detail("study", false);
          view(court ? "Court" + id : "Apron");
        };
      }
      label.title = id==="A"?"Open Apartments A steps":court
        ? "Open courtyard " + id
        : "Building " + id + " · Rutgers " + (4177 + "ABCD".indexOf(id));
    } else {
      label.textContent = labels[id];
      label.onclick = () => {
        closePanels();
        if (mode !== "study") detail("study", false);
        view(id);
      };
    }
    $("labels").append(label);
  }
  ids.forEach((key, i) => {
    const b = document.createElement("button");
    b.dataset.key = key;
    b.title = shortcuts[i].toUpperCase() + " · " + labels[key];
    const pic = new Image();
    pic.src = thumb[key];
    pic.alt = "";
    b.append(pic, document.createTextNode(labels[key]));
    b.onclick = () => {
      closePanels();
      if (
        (mode === "ground" && !["Overview", "Site", "Plaza","Campus"].includes(key)) ||
        (mode === "mass" &&
          ["Corner", "Street", "Brick", "Patina", "CourtWall", "Cinema"].includes(key))
      )
        detail("study", false);
      view(key);
    };
    $("shots").append(b);
  });
  // Let a mouse wheel reach the last cameras on narrower laptop screens.
  $("shots").addEventListener(
    "wheel",
    (e) => {
      const strip = e.currentTarget;
      if (
        e.ctrlKey ||
        Math.abs(e.deltaX) >= Math.abs(e.deltaY) ||
        strip.scrollWidth <= strip.clientWidth
      )
        return;
      e.preventDefault();
      strip.scrollLeft += e.deltaY * (e.deltaMode === 1 ? 18 : 1);
    },
    { passive: false },
  );
  for (const [trigger, id] of Object.entries(panelMap)) {
    $(trigger).onclick = () => {
      const show = $(id).hidden;
      closePanels();
      $(id).hidden = !show;
      $(trigger).setAttribute("aria-expanded", show);
    };
  }
  for (const b of $("modes").children) b.onclick = () => detail(b.dataset.mode);
  for (const key of inputs)
    $(key).onchange = () => {
      if (key === "gis" && $("gis").checked) view("Site");
      refresh();
    };
  $("reset").onclick = () => view(current);
  $("plus").onclick = () => zoom(1.32);
  $("minus").onclick = () => zoom(1 / 1.32);
  $("north").onclick = () => {
    flight = null;
    camera.position
      .sub(controls.target)
      .applyAxisAngle(new THREE.Vector3(0, 1, 0), -controls.getAzimuthalAngle())
      .add(controls.target);
    controls.update();
    schedule();
  };
  canvas.addEventListener("dblclick", (e) => {
    focusPoint.set((2 * e.clientX) / innerWidth - 1, 1 - (2 * e.clientY) / innerHeight);
    path.setFromCamera(focusPoint, camera);
    const hits = path.intersectObjects(
      items.filter((o) => o.visible && o.userData.layer !== "Footprints" && o.parent.visible && !o.parent.userData.building),
      true,
    );
    if (hits.length) {
      canvas.dataset.focus=hits[0].object.name||hits[0].object.parent.name;
      camera.position.add(hits[0].point).sub(controls.target);
      controls.target.copy(hits[0].point);
      controls.update();
      schedule();
    }
  });
  window.addEventListener("keydown", (e) => {
    if (e.altKey || e.ctrlKey || e.metaKey) return;
    if (e.key === "Escape") closePanels();
    else if (shortcuts.includes(e.key.toLowerCase()))
      $("shots").children[shortcuts.indexOf(e.key.toLowerCase())].click();
    else if (e.key.toLowerCase() === "r") $("reflections").click();
    else if (e.key.toLowerCase() === "m") $("finishes").click();
    else if (["+", "="].includes(e.key)) zoom(1.32);
    else if (e.key === "-") zoom(1 / 1.32);
    else if (e.key === "Home") view(current);
  });
  window.addEventListener("resize", setResolution);
}

async function start() {
  renderer = new THREE.WebGLRenderer({
    canvas,
    antialias: true,
    alpha: false,
    powerPreference: "high-performance",
  });
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  const binary = atob(MODEL_DATA);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
  const model = await new GLTFLoader().parseAsync(bytes.buffer, "");
  const overlay = await new GLTFLoader().parseAsync(Uint8Array.from(atob(GIS_DATA), c=>c.charCodeAt(0)).buffer, "");
  model.scene.add(overlay.scene);
  canvas.dataset.batched = batchFacades(model.scene);
  const byName = new Map();
  model.scene.traverse((o) => {
    if (o.isMesh) byName.set(o.material.name, o.material);
  });
  const filtering = Math.min(8, renderer.capabilities.getMaxAnisotropy());
  model.scene.traverse((o) => {
    if (o.userData.layer) items.push(o);
    if (!o.isMesh) return;
    if (!o.geometry.attributes.normal) o.geometry.computeVertexNormals();
    if (o.material.name === "B_BrickJoint") {
      finishes.push({ mesh: o, surface: o.material, plain: byName.get("Chalk") });
    } else if (["B_BuffBrick", "B_PatinaCopper"].includes(o.material.name)) {
      const node = o.userData.layer ? o : o.parent;
      const useStone = node.name.includes("Garden") || node.name.includes("Corner");
      finishes.push({
        mesh: o,
        surface: o.material,
        plain: byName.get(useStone ? "Stone" : "Chalk"),
      });
      for (const map of [o.material.map, o.material.normalMap, o.material.roughnessMap]) {
        map.anisotropy = filtering;
      }
    }
    // The site is one-sided. Only the buildings, plants and objects cast onto it.
    o.castShadow = ![
      "WalkSouth","Piazza","CurbSouth","Stripe","GrassSouth","Asphalt","ApronSouth",
      "Road",
      "Walk",
      "Curb",
      "Lawn",
      "Turf",
      "Moss",
      "Joint",
      "Meadow",
      "Lot",
      "Paint",
    ].includes(o.material.name);
    o.receiveShadow = true;
    o.material.shadowSide = THREE.BackSide;
    o.material.flatShading = !["Crown","GrassSouth","Piazza","WalkSouth","Asphalt"].includes(o.material.name);
    if (["WalkSouth","Piazza"].includes(o.material.name)) o.material.map.anisotropy=filtering;
    if (o.material.transmission) o.material.transmission = 0;
    if (o.material.name === "Canopy") o.material.color.set(0xb55760);
    if (o.material.name === "Print") {
      Object.assign(o.material, {
        depthTest: false,
        depthWrite: false,
        transparent: true,
        alphaTest: 0,
        opacity: 0.46,
      });
      o.castShadow = o.receiveShadow = false;
      o.renderOrder = 100;
    }
    if (o.material.name === "Paint") {
      o.castShadow = false;
      o.material.polygonOffset = true;
      o.material.polygonOffsetFactor = -1;
      o.material.polygonOffsetUnits = -2;
    }
  });
  scene.add(model.scene);
  model.scene.updateMatrixWorld(true);
  light();
  setGlass = campusLight(model.scene);
  reflections = glazing(renderer, model.scene, streetPoint);
  for(const building of model.scene.children.filter(o=>o.userData.building))
    building.traverse(o=>{if(o.isMesh) studyMaterials.set(o,o.material)});
  installControls();
  ui();
  setResolution();
  refresh();
  const startKey=location.hash.slice(1);
  view(ids.includes(startKey)?startKey:"Campus",false);
}
start().catch((err) => {
  console.error(err);
  $("loading").textContent =
    "This model needs WebGL 2. Open RuLive.html in a browser with graphics acceleration, or see the images in renders.";
  $("loading").classList.add("error");
});
