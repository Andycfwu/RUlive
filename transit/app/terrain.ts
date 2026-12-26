import { verifyPack } from "./landmarks.ts";

// Heights in metres above the viewer's 35 m NAVD88 origin. Each grid is
// independent of the surfaces currently visible or still being downloaded.
export const terrainIndex =
  "d234dca0fa9c8453dc6942156334ead0ae0e5a35f122be3e9c2ef7e7ce78279b";
export const tileSize = 112;
export type Cell = { x: number; z: number; hash: string };
export type Grid = {
  x: number;
  z: number;
  size: number;
  step: number;
  samples: Int16Array;
};
export type Terrain = { tiles: Cell[]; grade: Grid; road: Grid };

export async function decodeTerrain(data: ArrayBuffer): Promise<Terrain> {
  await verifyPack(data, terrainIndex);
  const view = new DataView(data);
  const length = view.getUint32(4, true);
  if (view.getUint32(0) !== 0x52554931 || length > 8192 || length % 4)
    throw Error("Invalid ground index");
  const meta = JSON.parse(
    new TextDecoder().decode(new Uint8Array(data, 8, length)),
  );
  const { size, x, z } = meta;
  const half = (size + 1) / 2;
  const start = 8 + length;
  if (
    meta.tile !== tileSize ||
    size !== 673 ||
    x !== -288 ||
    z !== -128 ||
    meta.origin?.[1] !== 35 ||
    data.byteLength !== start + 2 * (size * size + half * half) ||
    !Array.isArray(meta.tiles) ||
    meta.tiles.length > 64
  )
    throw Error("Unsupported ground grid");
  const tiles = meta.tiles.map(([x, z, hash]: [number, number, string]) => {
    if (
      !Number.isInteger(x) ||
      !Number.isInteger(z) ||
      x % tileSize ||
      z % tileSize ||
      !/^[a-f0-9]{64}$/.test(hash)
    )
      throw Error("Invalid cell");
    return { x, z, hash };
  });
  return {
    tiles,
    grade: {
      x,
      z,
      size: half,
      step: 2,
      samples: new Int16Array(data, start, half * half),
    },
    road: {
      x,
      z,
      size,
      step: 1,
      samples: new Int16Array(data, start + half * half * 2, size * size),
    },
  };
}

export async function decodeCell(data: ArrayBuffer, cell: Cell) {
  await verifyPack(data, cell.hash);
  const view = new DataView(data);
  const vertices = view.getUint32(8, true),
    count = view.getUint32(12, true);
  if (
    view.getUint32(0) !== 0x52554731 ||
    view.getInt16(4, true) !== cell.x ||
    view.getInt16(6, true) !== cell.z ||
    vertices > 65535 ||
    !vertices ||
    !count ||
    count % 3 ||
    data.byteLength !== 16 + vertices * 8 + count * 2
  )
    throw Error("Invalid terrain cell");
  return {
    vertices: new Int16Array(data, 16, vertices * 4),
    indices: new Uint16Array(data, 16 + vertices * 8, count),
  };
}

// Bilinear near a continuous surface. Ignore missing corners without reaching
// over a hole or accepting the general ground grid as evidence of a road.
export function heightAt(grid: Grid, x: number, z: number) {
  const u = (x - grid.x) / grid.step,
    v = (z - grid.z) / grid.step;
  const col = Math.floor(u),
    row = Math.floor(v);
  if (!(u >= 0 && v >= 0 && u < grid.size - 1 && v < grid.size - 1)) return;
  let total = 0,
    weight = 0;
  for (let j = 0; j <= 1; j++)
    for (let i = 0; i <= 1; i++) {
      const h = grid.samples[(row + j) * grid.size + col + i];
      if (h === -32768) continue;
      const w = (1 - Math.abs(u - col - i)) * (1 - Math.abs(v - row - j));
      total += h * w;
      weight += w;
    }
  return weight >= 0.5 ? total / (weight * 100) : undefined;
}

// Rank by the nearest edge so crossing a seam keeps both sides available.
export function nearbyTiles(
  tiles: Cell[],
  x: number,
  z: number,
  radius: number,
  resident: ReadonlySet<string>,
  limit: number,
) {
  return tiles
    .map((cell) => {
      const dx = Math.abs(cell.x - x),
        dz = Math.abs(cell.z - z);
      const distance = Math.hypot(
        Math.max(0, dx - tileSize / 2),
        Math.max(0, dz - tileSize / 2),
      );
      const keep = resident.has(cell.hash);
      return {
        cell,
        score: distance + Math.hypot(dx, dz) * 0.12 - (keep ? 15 : 0),
        eligible: distance < radius + (keep ? 18 : 8),
      };
    })
    .filter((e) => e.eligible)
    .sort((a, b) => a.score - b.score)
    .slice(0, limit)
    .map((e) => e.cell);
}

export type SurfaceFrame = {
  x: number;
  z: number;
  level: number;
  radius: number;
  strength: number;
  scale: number;
  terrain: Terrain;
  loaded: (x: number, z: number) => number;
};

// Match the feathering in the ground shader. A missing cell never raises
// a vehicle above the flat map. The same rule applies to detached cameras.
export function groundWeight(frame: SurfaceFrame, x: number, z: number) {
  const tile = frame.loaded(x, z);
  if (!tile) return 0;
  const d = Math.hypot(x - frame.x, z - frame.z) / frame.radius;
  const u = Math.max(0, Math.min(1, (d - 0.62) / 0.38));
  return edgeWeight(x, z) * tile * frame.strength * (1 - u * u * (3 - 2 * u));
}

function axle(
  road: Grid,
  x: number,
  z: number,
  sin: number,
  cos: number,
  distance: number,
) {
  const a = x + sin * distance,
    b = z - cos * distance;
  const left = heightAt(road, a - cos * 1.077, b - sin * 1.077);
  const right = heightAt(road, a + cos * 1.077, b + sin * 1.077);
  const middle = heightAt(road, a, b);
  if (
    left !== undefined &&
    right !== undefined &&
    Math.abs(right - left) < 0.18
  ) {
    return { height: (right + left) / 2, cross: (right - left) / 2.154 };
  }
  if (middle !== undefined) return { height: middle, cross: 0 };
}

// Front faces -Z. Derive pitch from axle heights using each body's actual
// wheel offsets, so a short shuttle need not straddle the same grade break.
export function roadSupport(
  road: Grid,
  x: number,
  z: number,
  bearing: number,
  front: number,
  rear: number,
) {
  const sin = Math.sin(bearing),
    cos = Math.cos(bearing);
  const a = axle(road, x, z, sin, cos, front),
    b = axle(road, x, z, sin, cos, -rear);
  const center = heightAt(road, x, z);
  if (a && b && front > 0 && rear > 0) {
    const slope = (a.height - b.height) / (front + rear);
    const height = b.height + slope * rear;
    if (
      Math.abs(slope) <= 0.13 &&
      (center === undefined || Math.abs(center - height) <= 0.2)
    )
      return {
        height,
        pitch: Math.atan(slope),
        roll: Math.atan((a.cross + b.cross) / 2),
        both: true,
      };
  }
  if (center === undefined) return;
  return { height: center, pitch: 0, roll: 0, both: false };
}

// A route can run just beyond the road mesh on a turn. In a detached
// camera, snapping to the camera altitude there would suspend or bury the
// wheels. Use only the ground height for display, never to infer a drivable
// surface, wheel slope, a different GPS fix, or a route.
export function seatVehicle(
  frame: SurfaceFrame,
  x: number,
  z: number,
  bearing: number,
  front: number,
  rear: number,
) {
  const weight = groundWeight(frame, x, z);
  if (!weight) return;
  const contact = roadSupport(frame.terrain.road, x, z, bearing, front, rear);
  const height = contact?.height ?? heightAt(frame.terrain.grade, x, z);
  if (height === undefined) return;
  return {
    mode: contact ? (contact.both ? "axles" : "pavement") : "ground",
    height: (height - frame.level) * frame.scale * weight,
    pitch: (contact?.pitch ?? 0) * weight,
    roll: (contact?.roll ?? 0) * weight,
  };
}

// Filter centimetre-level changes and grid-edge noise in the camera alone.
// Never lag far enough to pull the subject away from the marker. Re-anchor
// immediately on a new focus, a tab wake or a reduced-motion preference.
export function followGrade(
  previous: number | undefined,
  next: number,
  elapsed: number,
  reduced: boolean,
) {
  if (
    previous === undefined ||
    reduced ||
    elapsed > 300 ||
    Math.abs(next - previous) > 1.25 ||
    Math.abs(next - previous) < 0.001
  )
    return next;
  const residual = (previous - next) * Math.exp(-Math.max(0, elapsed) / 150);
  return next + Math.max(-0.16, Math.min(0.16, residual));
}

// The finished R8 surface is the union of two strips, narrower on the
// north lawn. Inset a few metres from the measured 2 m coverage grid and
// taper through the last 24 m so the cut edge never crosses the street.
export function edgeWeight(x: number, z: number) {
  const north = Math.min(x + 162, 272 - x, z + 120, 534 - z);
  const south = Math.min(x + 282, 361 - x, z - 153, 534 - z);
  const t = Math.max(0, Math.min(1, Math.max(north, south) / 24));
  return t * t * (3 - 2 * t);
}
