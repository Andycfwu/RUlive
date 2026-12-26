import { MercatorCoordinate, type Map as GLMap } from "maplibre-gl";
import {
  Box3,
  BufferAttribute,
  BufferGeometry,
  CanvasTexture,
  type Camera,
  DoubleSide,
  Frustum,
  Group,
  type Intersection,
  Mesh,
  MeshBasicMaterial,
  MeshLambertMaterial,
  PlaneGeometry,
  Raycaster,
  type Scene,
  Vector3,
} from "three";
import {
  anchor,
  detailBudget,
  detailOrder,
  entryZoom,
  nearLivingston,
  neighborhood,
  readLandmarks,
  type Bounds,
  type CampusPart,
} from "./landmarks";
import { groundWeight, type SurfaceFrame } from "./terrain";
import { replaceRelief } from "./landmarkRelief";

const base = MercatorCoordinate.fromLngLat(anchor);
const meter = base.meterInMercatorCoordinateUnits();

function mesh(part: CampusPart, material: MeshLambertMaterial) {
  const geometry = new BufferGeometry();
  geometry.setAttribute("position", new BufferAttribute(part.positions, 3));
  geometry.setAttribute("color", new BufferAttribute(part.colors, 3, true));
  geometry.setIndex(new BufferAttribute(part.indices, 1));
  geometry.computeBoundingBox();
  geometry.computeBoundingSphere();
  const result = new Mesh(geometry, material);
  result.position.set(part.x, 0, part.z);
  result.scale.setScalar(0.01);
  return result;
}
type Site = {
  id: number;
  grade: number;
  blend: { value: number };
  detail?: string;
  low: ReturnType<typeof mesh>;
  high?: ReturnType<typeof mesh>;
  shadow?: ReturnType<typeof shadow>;
  bounds: Bounds;
  blockedUntil: number;
};

// Project the low-poly shell once. A blurred silhouette grounds the walls
// without a second scene pass, shadow map or any work as the camera turns.
function shadow(part: CampusPart, bounds: Bounds, dark: boolean) {
  const canvas = document.createElement("canvas");
  const size = (canvas.width = canvas.height = 128);
  const ctx = canvas.getContext("2d");
  if (!ctx) return;
  const width = bounds.right - bounds.left + 28;
  const depth = bounds.bottom - bounds.top + 28;
  const x = bounds.left - 7;
  const z = bounds.top - 7;
  const xy = [];
  for (let i = 0; i < part.positions.length; i += 3) {
    const h = part.positions[i + 1] / 100;
    xy.push([
      ((part.x + part.positions[i] / 100 + h * 0.36 - x) / width - 1) * size,
      ((part.z + part.positions[i + 2] / 100 + h * 0.27 - z) / depth) * size,
    ]);
  }
  // Nonzero fill makes one silhouette even for overlapping triangles.
  ctx.beginPath();
  for (let i = 0; i < part.indices.length; i += 3) {
    const [ax, ay] = xy[part.indices[i]];
    const [bx, by] = xy[part.indices[i + 1]];
    const [cx, cy] = xy[part.indices[i + 2]];
    if ((bx - ax) * (cy - ay) <= (by - ay) * (cx - ax)) continue;
    ctx.moveTo(ax, ay);
    ctx.lineTo(bx, by);
    ctx.lineTo(cx, cy);
    ctx.closePath();
  }
  ctx.shadowOffsetX = size;
  ctx.shadowBlur = 3;
  ctx.shadowColor = "#000";
  ctx.fill();
  const shade = new Mesh(
    new PlaneGeometry(width, depth),
    new MeshBasicMaterial({
      transparent: true,
      opacity: dark ? 0.29 : 0.19,
      depthWrite: false,
      map: new CanvasTexture(canvas),
    }),
  );
  shade.rotation.x = -Math.PI / 2;
  shade.position.set(x + width / 2, 0.011, z + depth / 2);
  shade.renderOrder = -1;
  return shade;
}
function geographic(b: Bounds) {
  const nw = new MercatorCoordinate(
    base.x + b.left * meter,
    base.y + b.top * meter,
  ).toLngLat();
  const se = new MercatorCoordinate(
    base.x + b.right * meter,
    base.y + b.bottom * meter,
  ).toLngLat();
  return { left: nw.lng, right: se.lng, top: se.lat, bottom: nw.lat };
}

// Camera.projectionMatrix includes MapLibre's view transform. Trace three
// short sight lines from its near plane to the bus, using the cheap distance
// mesh even when a detailed facade is displayed. No per-frame GPU readback.
function visibility() {
  const ray = new Raycaster(),
    near = new Vector3(),
    point = new Vector3();
  const hits: Intersection[] = [];
  return (
    camera: Camera,
    bus: Group | undefined,
    sites: Site[],
    now: number,
  ) => {
    if (bus) {
      for (const fraction of [0, -0.44, 0.44]) {
        point
          .set(0, 1.7, bus.userData.length * fraction)
          .applyQuaternion(bus.quaternion)
          .add(bus.position);
        near.copy(point).applyMatrix4(camera.projectionMatrix);
        near.z = -1;
        near.applyMatrix4(camera.projectionMatrixInverse);
        ray.far = point.distanceTo(near);
        ray.set(near, point.sub(near).normalize());
        for (const site of sites) {
          if (!(site.high ?? site.low).visible || site.blockedUntil > now + 80)
            continue;
          hits.length = 0;
          ray.intersectObject(site.low, false, hits);
          if (hits.length) site.blockedUntil = now + 120;
        }
      }
    }
  };
}

// All geometry lives in the rider map's existing WebGL context. The
// neighborhood is atomic. Each facade can fail or be evicted independently.
export function landmarkLayer(map: GLMap, scene: Scene, dark: boolean) {
  const group = new Group();
  scene.add(group);
  const sites: Site[] = [];
  const loading = new Map<number, AbortController>();
  const retry = new Map<number, number>();
  const nav = navigator as Navigator & {
    deviceMemory?: number;
    connection?: { saveData?: boolean };
  };
  const slots = detailBudget(
    nav.hardwareConcurrency,
    nav.deviceMemory,
    !!nav.connection?.saveData,
  );
  const checkVisibility = visibility();
  const frustum = new Frustum(),
    box = new Box3();
  const canvas = map.getCanvas();
  const reveal = new Vector3();
  let restore: (() => void) | undefined;
  // Bake the existing silhouette masks once into a shared atlas. Sampling
  // in ground coordinates lets the shadow cross curbs and slopes without
  // intersecting them or requiring a live depth map on every camera move.
  let atlas: CanvasTexture | undefined;
  function shadows(small: boolean) {
    if (atlas) return atlas;
    const canvas = document.createElement("canvas");
    canvas.width = canvas.height = small ? 512 : 1024;
    const context = canvas.getContext("2d");
    if (!context) return;
    const unit = canvas.width / 704;
    context.scale(unit, unit);
    context.translate(304, 160);
    for (const { shadow } of sites) {
      if (!shadow?.material.map) continue;
      const { width, height } = shadow.geometry.parameters;
      context.drawImage(
        shadow.material.map.image as HTMLCanvasElement,
        shadow.position.x - width / 2,
        shadow.position.z - height / 2,
        width,
        height,
      );
    }
    atlas = new CanvasTexture(canvas);
    return atlas;
  }
  let last = 0;
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  function record() {
    if (!sites.length) {
      delete canvas.dataset.landmarks;
      delete canvas.dataset.facades;
      delete canvas.dataset.faded;
      return;
    }
    canvas.dataset.landmarks = String(sites.length);
    canvas.dataset.facades = sites
      .filter((s) => s.high)
      .map((s) => s.id)
      .join(",");
  }
  function release(site: Site) {
    if (!site.high) return;
    group.remove(site.high);
    site.high.geometry.dispose();
    site.high = undefined;
    site.low.visible = true;
  }
  function unload() {
    for (const request of loading.values()) request.abort();
    loading.clear();
    if (!sites.length) return;
    atlas?.dispose();
    atlas = undefined;
    restore?.();
    restore = undefined;
    for (const site of sites) {
      release(site);
      site.shadow?.geometry.dispose();
      site.shadow?.material.map?.dispose();
      site.shadow?.material.dispose();
      site.low.geometry.dispose();
      site.low.material.dispose();
    }
    sites.length = 0;
    group.clear();
    record();
  }
  function install(parts: CampusPart[]) {
    for (const part of parts) {
      const low = mesh(
        part,
        new MeshLambertMaterial({
          vertexColors: true,
          flatShading: true,
          side: DoubleSide,
          color: dark ? 0x8898b4 : 0xffffff,
        }),
      );
      low.material.forceSinglePass = true;
      // Keep the rest of an overpass or long facade visible. Only the
      // occluding material blends near the bus in screen space. It still
      // writes depth, so the far side of the building cannot bleed through.
      const blend = { value: 0 };
      low.material.onBeforeCompile = (shader) => {
        shader.uniforms.groundBlend = blend;
        shader.vertexShader =
          "uniform float groundBlend;\n" +
          shader.vertexShader.replace(
            "#include <begin_vertex>",
            `#include <begin_vertex>
           transformed.y=mix(max(position.y,2.0),position.y,groundBlend);`,
          );
        shader.uniforms.busReveal = { value: reveal };
        shader.fragmentShader =
          "uniform vec3 busReveal;\n" +
          shader.fragmentShader.replace(
            "#include <opaque_fragment>",
            `#ifndef OPAQUE
            float radius = max(busReveal.z, 1.0);
            float edge = smoothstep(radius, 2.2 * radius, distance(gl_FragCoord.xy, busReveal.xy));
            diffuseColor.a = mix(diffuseColor.a, 1.0, edge);
          #endif
          #include <opaque_fragment>`,
          );
      };
      const { min, max } = low.geometry.boundingBox!;
      const bounds = {
        left: part.x + min.x / 100,
        right: part.x + max.x / 100,
        top: part.z + min.z / 100,
        bottom: part.z + max.z / 100,
      };
      const contact = part.id ? shadow(part, bounds, dark) : undefined;
      if (contact) group.add(contact);
      group.add(low);
      sites.push({
        id: part.id,
        grade: part.baseMM / 1000,
        blend,
        low,
        bounds,
        detail: part.detail,
        shadow: contact,
        blockedUntil: 0,
      });
    }
    restore = replaceRelief(
      map,
      dark,
      sites.filter((s) => s.detail).map((s) => geographic(s.bounds)),
    );
  }

  function request(site?: Site) {
    const id = site?.id ?? -1;
    if (loading.has(id) || performance.now() < (retry.get(id) ?? 0)) return;
    const controller = new AbortController();
    loading.set(id, controller);
    const timeout = setTimeout(() => controller.abort(), 10000);
    void readLandmarks(site?.detail ?? neighborhood, controller.signal)
      .then((parts) => {
        if (controller.signal.aborted) return;
        if (site) {
          if (parts[0].id !== id) throw Error("Wrong landmark");
          site.high = mesh(parts[0], site.low.material);
          site.low.visible = false;
          group.add(site.high);
        } else install(parts);
        retry.delete(id);
        record();
      })
      .catch(() => {
        if (loading.get(id) !== controller) return;
        if (!site) unload();
        retry.set(id, performance.now() + 30000);
      })
      .finally(() => {
        clearTimeout(timeout);
        if (loading.get(id) === controller) {
          loading.delete(id);
          map.triggerRepaint();
        }
      });
  }

  function update(
    camera: Camera,
    origin: MercatorCoordinate,
    unit: number,
    bus?: Group,
    frame?: SurfaceFrame,
  ) {
    const zoom = map.getZoom();
    if (zoom < entryZoom || !nearLivingston(map.getCenter())) {
      unload();
      return false;
    }
    if (!sites.length) {
      if (!document.hidden) request();
      return false;
    }
    const now = performance.now();
    const x = (origin.x - base.x) / meter,
      z = (origin.y - base.y) / meter;
    group.position.set((-x * meter) / unit, 0, (-z * meter) / unit);
    group.scale.setScalar(meter / unit);
    group.scale.y *= Math.min(1, Math.max(0.015, (zoom - entryZoom) / 0.65));

    const budget = slots(now);
    const heading =
      bus && bus.position.length() < 45 ? -bus.rotation.y : undefined;
    const order = detailOrder(
      sites
        .filter((s) => s.detail)
        .map((s) => ({
          id: s.id,
          bounds: s.bounds,
          resident: !!s.high || loading.has(s.id),
        })),
      x,
      z,
      zoom,
      heading,
      budget,
    );
    for (const site of sites) {
      if (order.includes(site.id)) continue;
      loading.get(site.id)?.abort();
      loading.delete(site.id);
      if (site.high) {
        release(site);
        record();
      }
    }
    if (!document.hidden)
      for (const id of order) {
        if (loading.size >= Math.min(2, budget)) break;
        const site = sites.find((s) => s.id === id)!;
        if (!site.high) request(site);
      }
    // Keep each building rigid. Restore its original grade and below-grade
    // walls, including both detail levels and the independently authored bridge.
    for (const site of sites) {
      const b = site.bounds;
      const weight = frame
        ? groundWeight(
            frame,
            Math.max(b.left, Math.min(b.right, x)),
            Math.max(b.top, Math.min(b.bottom, z)),
          )
        : 0;
      const height = weight * (site.grade - (frame?.level ?? 0));
      site.blend.value = weight;
      if (site.shadow) {
        site.shadow.material.opacity = (dark ? 0.29 : 0.19) * (1 - weight);
        site.shadow.visible = weight < 0.99;
      }
      site.low.position.y = height;
      if (site.high) site.high.position.y = height;
    }
    group.updateMatrixWorld(true);
    // A tall, narrow viewport intersects the very large bounding spheres of
    // adjacent blocks. Use the actual boxes before submitting their indices.
    frustum.setFromProjectionMatrix(camera.projectionMatrix);
    for (const site of sites) {
      const shell = site.high ?? site.low;
      shell.visible = frustum.intersectsBox(
        box.copy(shell.geometry.boundingBox!).applyMatrix4(shell.matrixWorld),
      );
    }
    if (bus) {
      reveal.copy(bus.position);
      reveal.y += 1.7;
      reveal.applyMatrix4(camera.projectionMatrix);
      reveal.set(
        ((reveal.x + 1) * canvas.width) / 2,
        ((reveal.y + 1) * canvas.height) / 2,
        (Math.max(34, 8.5 * unit * 512 * 2 ** zoom) * canvas.width) /
          canvas.clientWidth,
      );
    }
    checkVisibility(camera, bus, sites, now);
    const step = reduced.matches ? 1 : Math.min(1, (now - last) / 145);
    last = now;
    let changing = false;
    const faded = [];
    for (const site of sites) {
      const material = site.low.material;
      const blocked = bus && site.blockedUntil > now;
      const goal = blocked ? 0.045 : 1;
      if (blocked) faded.push(site.id);
      if (material.opacity === goal) continue;
      material.opacity +=
        Math.sign(goal - material.opacity) *
        Math.min(step, Math.abs(goal - material.opacity));
      const transparent = material.opacity < 1;
      if (material.transparent !== transparent) {
        material.transparent = transparent;
        material.needsUpdate = true;
      }
      changing ||= material.opacity !== goal;
    }
    const signature = faded.join(",");
    if (canvas.dataset.faded !== signature) canvas.dataset.faded = signature;
    if (changing) map.triggerRepaint();
    return true;
  }
  return {
    ready: () => sites.length > 0,
    shadows,
    update,
    unload,
    dispose() {
      unload();
      scene.remove(group);
    },
  };
}
