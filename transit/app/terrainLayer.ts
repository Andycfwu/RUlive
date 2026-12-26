import { MercatorCoordinate, type Map as GLMap } from "maplibre-gl";
import {
  Box3,
  Frustum,
  BufferAttribute,
  BufferGeometry,
  Color,
  DoubleSide,
  Mesh,
  Scene,
  ShaderMaterial,
  Vector4,
  type Texture,
  type Camera,
  type WebGLRenderer,
} from "three";
import { anchor, nearLivingston, readPack } from "./landmarks";
import {
  decodeCell,
  decodeTerrain,
  heightAt,
  followGrade,
  edgeWeight,
  nearbyTiles,
  terrainIndex,
  tileSize,
  type SurfaceFrame,
  type Cell,
  type Terrain,
} from "./terrain";

const base = MercatorCoordinate.fromLngLat(anchor);
const meter = base.meterInMercatorCoordinateUnits();

// The same vertex buffer and footprint serve both themes. Colors are
// calibrated in display space to the roads and lawns of the rider map.
function surface(dark: boolean) {
  const palette = dark
    ? [
        0, 0x505c6b, 0xdce0dc, 0x939da6, 0x214d36, 0x293932, 0x614a49, 0x394451,
        0xe2b74d, 0x303638, 0x7d858a, 0x6e747a,
      ]
    : [
        0, 0xbbb8b2, 0xfffef6, 0xe5e0d4, 0xb5d99a, 0x988266, 0xc28c77, 0xc5c2ba,
        0xefc352, 0x88877f, 0xf2eee5, 0xe7dfd0,
      ];
  return new ShaderMaterial({
    side: DoubleSide,
    transparent: true,
    forceSinglePass: true,
    uniforms: {
      palette: {
        value: palette.map((c) => new Color(c).convertLinearToSRGB()),
      },
      mask: { value: null },
      shade: { value: dark ? 0.27 : 0.145 },
      coach: { value: new Vector4() },
      halfLength: { value: 0 },
      cellFade: { value: 1 },
      radius: { value: 1 },
      strength: { value: 1 },
    },
    vertexShader: `
   attribute float surface;
   attribute float coverage;
   uniform vec3 palette[12];
   uniform float radius;
   varying vec3 tone;
   varying vec3 point;
   varying vec2 shadowUV;
   varying float edge;
   void main(){
     tone=palette[int(surface)];
     edge=coverage;
     shadowUV=vec2((position.x+304.)/704.,1.-(position.z+160.)/704.);
     point=(modelMatrix*vec4(position,1.)).xyz;
     // Fade the elevation with coverage too. Vehicles and buildings
     // use the same falloff in groundWeight at the transition to 2D.
     point.y*=edge*(1.-smoothstep(.62,1.,length(point.xz)/radius));
     gl_Position=projectionMatrix*viewMatrix*vec4(point,1.);
   }`,
    fragmentShader: `
   uniform sampler2D mask;
   uniform float shade;
   uniform float cellFade;
   uniform vec4 coach;
   uniform float halfLength;
   uniform float radius;
   uniform float strength;
   varying vec3 point;
   varying vec2 shadowUV;
   varying float edge;
   varying vec3 tone;
   void main(){
     float alpha=edge*strength*cellFade*(1.-smoothstep(.62,1.,length(point.xz)/radius));
     if(alpha<.005)discard;
     vec3 n=normalize(cross(dFdx(point),dFdy(point)));
     if(n.y<0.)n=-n;
     float diffuse=clamp(dot(n,normalize(vec3(-.45,.83,-.36))),0.,1.);
     float light=1.-texture2D(mask,shadowUV).a*shade;
     // Selected coach contact follows the actual pavement, including camber.
     if(halfLength>0.){
       vec2 local=point.xz-coach.xy-vec2(.28,.21);
       vec2 d=abs(vec2(dot(local,coach.wz),dot(local,vec2(-coach.z,coach.w))))-vec2(1.22,halfLength);
       light*=.64+.36*smoothstep(-.15,.87,max(d.x,d.y));
     }
     gl_FragColor=vec4(tone*light*(.76+.29*diffuse),alpha);
   }`,
  });
}

function groundMesh(
  cell: Cell,
  data: Awaited<ReturnType<typeof decodeCell>>,
  material: ShaderMaterial,
) {
  const geo = new BufferGeometry();
  const n = data.vertices.length / 4;
  const xyz = new Float32Array(n * 3),
    kind = new Uint8Array(n),
    coverage = new Uint8Array(n);
  for (let i = 0; i < n; i++) {
    xyz[i * 3] = cell.x + data.vertices[i * 4] / 100;
    xyz[i * 3 + 1] = data.vertices[i * 4 + 1] / 1000;
    xyz[i * 3 + 2] = cell.z + data.vertices[i * 4 + 2] / 100;
    coverage[i] = Math.round(255 * edgeWeight(xyz[i * 3], xyz[i * 3 + 2]));
    kind[i] = data.vertices[i * 4 + 3];
  }
  geo.setAttribute("position", new BufferAttribute(xyz, 3));
  geo.setAttribute("coverage", new BufferAttribute(coverage, 1, true));
  geo.setAttribute("surface", new BufferAttribute(kind, 1));
  geo.setIndex(new BufferAttribute(data.indices, 1));
  geo.computeBoundingBox();
  const obj = new Mesh(geo, material);
  obj.frustumCulled = false; // Exact box test below, including grade.
  obj.userData.x = cell.x;
  obj.userData.z = cell.z;
  obj.userData.since = performance.now();
  obj.userData.fade = 0;
  obj.onBeforeRender = () => {
    material.uniforms.cellFade.value = obj.userData.fade;
    material.uniformsNeedUpdate = true;
  };
  return obj;
}

// One extra pass in the same WebGL context, below MapLibre's labels, route
// casing and stop pins. Leaving the area frees the grid and every GPU buffer.
export function terrainLayer(map: GLMap, dark: boolean) {
  const scene = new Scene(),
    material = surface(dark);
  const canvas = map.getCanvas();
  const frustum = new Frustum(),
    box = new Box3();
  const active = new Map<string, ReturnType<typeof groundMesh>>();
  const pending = new Map<string, AbortController>();
  const retry = new Map<string, number>();
  let frame: SurfaceFrame | undefined;
  function loaded(x: number, z: number) {
    for (const obj of active.values()) {
      if (
        Math.abs(obj.userData.x - x) <= tileSize / 2 &&
        Math.abs(obj.userData.z - z) <= tileSize / 2
      )
        return obj.userData.fade as number;
    }
    return 0;
  }
  let data: Terrain | undefined;
  const nav = navigator as Navigator & {
    deviceMemory?: number;
    connection?: { saveData?: boolean };
  };
  const small =
    Math.min(canvas.clientWidth, canvas.clientHeight) <= 375 ||
    nav.hardwareConcurrency <= 4 ||
    (nav.deviceMemory ?? 8) <= 4;
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  let start = 0,
    last = 0,
    previous: number | undefined;
  function release(key: string) {
    const obj = active.get(key);
    if (obj) {
      scene.remove(obj);
      obj.geometry.dispose();
      active.delete(key);
    }
    pending.get(key)?.abort();
    pending.delete(key);
  }
  function unload() {
    if (!data && !pending.size && !active.size) return;
    for (const key of pending.keys()) release(key);
    for (const key of active.keys()) release(key);
    data = undefined;
    start = 0;
    previous = undefined;
    material.uniforms.mask.value = null;
    delete canvas.dataset.terrain;
  }
  function request(cell?: Cell) {
    const key = cell?.hash ?? terrainIndex;
    if (
      pending.has(key) ||
      active.has(key) ||
      performance.now() < (retry.get(key) ?? 0)
    )
      return;
    const ctrl = new AbortController();
    pending.set(key, ctrl);
    const timer = setTimeout(() => ctrl.abort(), 10000);
    void readPack(key, ctrl.signal)
      .then(async (raw) => {
        if (!cell) {
          const result = await decodeTerrain(raw);
          if (!ctrl.signal.aborted) data = result;
        } else {
          const decoded = await decodeCell(raw, cell);
          if (ctrl.signal.aborted) return;
          const mesh = groundMesh(cell, decoded, material);
          active.set(key, mesh);
          scene.add(mesh);
          start ||= performance.now();
        }
        retry.delete(key);
      })
      .catch(() => {
        if (pending.get(key) === ctrl)
          retry.set(key, performance.now() + 30000);
      })
      .finally(() => {
        clearTimeout(timer);
        if (pending.get(key) === ctrl) {
          pending.delete(key);
          map.triggerRepaint();
        }
      });
  }
  function draw(
    renderer: WebGLRenderer,
    camera: Camera,
    origin: MercatorCoordinate,
    unit: number,
    shadows: ((small: boolean) => Texture | undefined) | undefined,
    bus?: { x: number; z: number; bearing: number; length: number },
  ) {
    frame = undefined;
    const zoom = map.getZoom();
    if (
      !shadows ||
      !nearLivingston(map.getCenter()) ||
      zoom < 17.35 ||
      nav.connection?.saveData
    ) {
      unload();
      return;
    }
    if (document.hidden) return;
    if (!data) {
      request();
      return;
    }
    const x = (origin.x - base.x) / meter,
      z = (origin.y - base.y) / meter;
    const radius = Math.min(
      small ? 108 : 143,
      Math.max(79, 126 * 2 ** (18.7 - zoom)),
    );
    const scale = meter / unit;
    frustum.setFromProjectionMatrix(camera.projectionMatrix);
    // Include up to 10 m of measured triangle overhang, the grade range
    // and a little distance ahead of a pan. Give existing cells extra room
    // so a small change of heading doesn't trigger a download loop.
    const candidates = data.tiles.filter((cell) => {
      const dx = (cell.x - x) * scale,
        dz = (cell.z - z) * scale;
      const half =
        (tileSize / 2 +
          10 +
          (active.has(cell.hash) || pending.has(cell.hash) ? 19 : 7)) *
        scale;
      box.min.set(dx - half, -12, dz - half);
      box.max.set(dx + half, 12, dz + half);
      return frustum.intersectsBox(box);
    });
    const wanted = nearbyTiles(
      candidates,
      x,
      z,
      radius,
      new Set([...active.keys(), ...pending.keys()]),
      small ? 6 : 10,
    );
    const keys = new Set(wanted.map((c) => c.hash));
    for (const key of pending.keys()) if (!keys.has(key)) release(key);
    for (const key of active.keys()) if (!keys.has(key)) release(key);
    for (const cell of wanted) {
      if (pending.size >= 2) break;
      request(cell);
    }
    if (!active.size) {
      delete canvas.dataset.terrain;
      return;
    }
    const count = String(active.size);
    if (canvas.dataset.terrain !== count) canvas.dataset.terrain = count;
    const now = performance.now();
    const fade = reduced.matches ? 1 : Math.min(1, (now - start) / 240);
    const strength = fade * Math.min(1, (zoom - 17.35) / 0.68);
    let fading = false;
    for (const mesh of active.values()) {
      mesh.userData.fade = reduced.matches
        ? 1
        : Math.min(1, (now - mesh.userData.since) / 185);
      fading ||= mesh.userData.fade < 1;
    }
    material.uniforms.mask.value = shadows(small);
    material.uniforms.halfLength.value = bus ? bus.length / 2 : 0;
    if (bus)
      material.uniforms.coach.value.set(
        bus.x,
        bus.z,
        Math.sin(bus.bearing),
        Math.cos(bus.bearing),
      );
    material.uniforms.radius.value = radius;
    material.uniforms.strength.value = strength;
    // All surfaces and vehicles share this origin. Changing it moves the
    // view vertically without disturbing MapLibre input or the GPS track.
    const target =
      heightAt(data.road, x, z) ?? heightAt(data.grade, x, z) ?? previous ?? 0;
    const level = followGrade(previous, target, now - last, reduced.matches);
    previous = level;
    last = now;
    if (fade < 1 || fading || level !== target) map.triggerRepaint();
    frame = { x, z, level, radius, strength, scale, terrain: data, loaded };
    scene.scale.set(scale, scale * strength, scale);
    scene.position.set(-x * scale, -level * scale * strength, -z * scale);
    scene.updateMatrixWorld(true);
    for (const mesh of active.values()) {
      box.copy(mesh.geometry.boundingBox!).applyMatrix4(mesh.matrixWorld);
      box.min.y = Math.min(box.min.y, 0);
      box.max.y = Math.max(box.max.y, 0);
      mesh.visible = frustum.intersectsBox(box);
    }
    renderer.resetState();
    renderer.render(scene, camera);
  }
  return {
    draw,
    frame: () => frame,
    unload,
    dispose() {
      unload();
      material.dispose();
    },
  };
}
