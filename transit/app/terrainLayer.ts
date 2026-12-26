import { MercatorCoordinate, type Map as GLMap } from "maplibre-gl";
import {
  BufferAttribute,
  BufferGeometry,
  Color,
  DoubleSide,
  Mesh,
  Scene,
  ShaderMaterial,
  Vector2,
  type Camera,
  type WebGLRenderer,
} from "three";
import { anchor, nearLivingston, readPack } from "./landmarks";
import {
  decodeCell,
  decodeTerrain,
  heightAt,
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
      center: { value: new Vector2() },
      radius: { value: 1 },
      strength: { value: 1 },
    },
    vertexShader: `
   attribute float surface;
   uniform vec3 palette[12];
   varying vec3 tone;
   varying vec3 point;
   void main(){
     tone=palette[int(surface)];
     point=(modelMatrix*vec4(position,1.)).xyz;
     gl_Position=projectionMatrix*viewMatrix*vec4(point,1.);
   }`,
    fragmentShader: `
   uniform vec2 center;
   uniform float radius;
   uniform float strength;
   varying vec3 point;
   varying vec3 tone;
   void main(){
     float alpha=strength*(1.-smoothstep(.62,1.,distance(point.xz,center)/radius));
     if(alpha<.005)discard;
     vec3 n=normalize(cross(dFdx(point),dFdy(point)));
     if(n.y<0.)n=-n;
     float diffuse=clamp(dot(n,normalize(vec3(-.45,.83,-.36))),0.,1.);
     gl_FragColor=vec4(tone*(.76+.29*diffuse),alpha);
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
    kind = new Uint8Array(n);
  for (let i = 0; i < n; i++) {
    xyz[i * 3] = cell.x + data.vertices[i * 4] / 100;
    xyz[i * 3 + 1] = data.vertices[i * 4 + 1] / 1000;
    xyz[i * 3 + 2] = cell.z + data.vertices[i * 4 + 2] / 100;
    kind[i] = data.vertices[i * 4 + 3];
  }
  geo.setAttribute("position", new BufferAttribute(xyz, 3));
  geo.setAttribute("surface", new BufferAttribute(kind, 1));
  geo.setIndex(new BufferAttribute(data.indices, 1));
  geo.computeBoundingSphere();
  return new Mesh(geo, material);
}

// One extra pass in the same WebGL context, below MapLibre's labels, route
// casing and stop pins. Leaving the area frees the grid and every GPU buffer.
export function terrainLayer(map: GLMap, dark: boolean) {
  const scene = new Scene(),
    material = surface(dark);
  const canvas = map.getCanvas();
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
        return true;
    }
    return false;
  }
  let data: Terrain | undefined;
  const nav = navigator as Navigator & {
    deviceMemory?: number;
    connection?: { saveData?: boolean };
  };
  const small = nav.hardwareConcurrency <= 4 || (nav.deviceMemory ?? 8) <= 4;
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  let start = 0;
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
          mesh.userData.x = cell!.x;
          mesh.userData.z = cell!.z;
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
    ready: boolean,
  ) {
    frame = undefined;
    const zoom = map.getZoom();
    if (
      !ready ||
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
    const wanted = nearbyTiles(
      data.tiles,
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
    if (fade < 1) map.triggerRepaint();
    material.uniforms.radius.value = radius;
    material.uniforms.strength.value = strength;
    const scale = meter / unit;
    const level = heightAt(data.road, x, z) ?? heightAt(data.grade, x, z) ?? 0;
    frame = { x, z, level, radius, strength, scale, terrain: data, loaded };
    scene.scale.set(scale, scale * strength, scale);
    scene.position.set(-x * scale, -level * scale * strength, -z * scale);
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
