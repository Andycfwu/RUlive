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
