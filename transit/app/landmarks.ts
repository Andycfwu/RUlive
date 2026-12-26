// RuLive 14.5, 00c81be50019. Only the private release has the matching
// content-addressed map assets. Never put the source campus in the app bundle.
export const neighborhood =
  "be55b267b976eaac65ab17fd82434440654316931949a72eae7d7e043bc62ee0";
export const anchor: [number, number] = [-74.43821356277195, 40.52538505441245];
const digest = /^[a-f0-9]{64}$/;
export const entryZoom = 16.5;

// Include a margin for the far part of a tilted phone viewport.
export function nearLivingston({ lng, lat }: { lng: number; lat: number }) {
  return lng > -74.445 && lng < -74.431 && lat > 40.518 && lat < 40.529;
}

export type Bounds = {
  left: number;
  right: number;
  top: number;
  bottom: number;
};
export type CampusPart = {
  id: number;
  x: number;
  z: number;
  baseMM: number;
  detail?: string;
  positions: Int16Array;
  colors: Uint8Array;
  indices: Uint16Array | Uint32Array;
};

// Only decode digest-checked local packs. Header + aligned attribute arrays,
// no glTF extensions, remote textures, URLs or runtime reprojection of vertices.
export async function verifyPack(buffer: ArrayBuffer, hash: string) {
  if (buffer.byteLength > 1_500_000 || !digest.test(hash))
    throw Error("Invalid landmark pack");
  const bytes = new Uint8Array(await crypto.subtle.digest("SHA-256", buffer));
  const actual = Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join(
    "",
  );
  if (actual !== hash) throw Error("Landmark digest mismatch");
}

export async function decodeLandmarks(
  buffer: ArrayBuffer,
  hash: string,
): Promise<CampusPart[]> {
  await verifyPack(buffer, hash);
  const length = new DataView(buffer).getUint32(0, true);
  if (length > 4096 || length % 4) throw Error("Bad landmark header");
  const header = JSON.parse(
    new TextDecoder().decode(new Uint8Array(buffer, 4, length)),
  );
  if (
    !Array.isArray(header) ||
    header.length !== (hash === neighborhood ? 11 : 1)
  )
    throw Error("Bad landmark count");
  let offset = 4 + length;
  const parts = header.map(
    ({ id, x, z, baseMM, vertices, indices, detail }) => {
      if (
        ![id, x, z, baseMM, vertices, indices].every(Number.isSafeInteger) ||
        vertices <= 0 ||
        indices <= 0 ||
        indices % 3 ||
        (detail !== undefined && !digest.test(detail))
      )
        throw Error("Invalid landmark");
      const positions = new Int16Array(buffer, offset, vertices * 3);
      const colors = new Uint8Array(
        buffer,
        offset + positions.byteLength,
        vertices * 3,
      );
      offset = (offset + positions.byteLength + colors.byteLength + 3) & ~3;
      const Index = vertices <= 65535 ? Uint16Array : Uint32Array;
      const triangles = new Index(buffer, offset, indices);
      offset = (offset + triangles.byteLength + 3) & ~3;
      return {
        id,
        x,
        z,
        baseMM,
        detail,
        positions,
        colors,
        indices: triangles,
      };
    },
  );
  if (offset !== buffer.byteLength) throw Error("Invalid landmark size");
  return parts;
}

export async function readPack(hash: string, signal: AbortSignal) {
  if (!digest.test(hash)) throw Error("Invalid landmark name");
  const response = await fetch("/rulive/" + hash + ".bin", {
    signal,
    redirect: "error",
    credentials: "omit",
  });
  if (
    !response.ok ||
    Number(response.headers.get("content-length")) > 1_500_000
  )
    throw Error("Landmark unavailable");
  return response.arrayBuffer();
}

export async function readLandmarks(hash: string, signal: AbortSignal) {
  return decodeLandmarks(await readPack(hash, signal), hash);
}

// Bounds in anchor-relative east/south metres. Compare individual polygons
// because tile producers can combine a whole district into one MultiPolygon.
export function overlapsBuilding(p: Bounds, b: Bounds) {
  const width = Math.min(p.right, b.right) - Math.max(p.left, b.left);
  const height = Math.min(p.bottom, b.bottom) - Math.max(p.top, b.top);
  if (width <= 0 || height <= 0) return false;
  const shared = width * height;
  return (
    shared > (p.right - p.left) * (p.bottom - p.top) * 0.67 &&
    shared > (b.right - b.left) * (b.bottom - b.top) * 0.52
  );
}

export type Candidate = { id: number; bounds: Bounds; resident: boolean };
function distance(b: Bounds, x: number, z: number) {
  return Math.hypot(
    Math.max(b.left - x, 0, x - b.right),
    Math.max(b.top - z, 0, z - b.bottom),
  );
}

// Keep some hysteresis in both zoom and distance. Spend remaining slots
// slightly ahead of the vehicle, without tying coverage to a particular route.
export function detailOrder(
  items: Candidate[],
  x: number,
  z: number,
  zoom: number,
  heading: number | undefined,
  slots: number,
) {
  if (zoom < 17.65 || slots === 0) return [];
  const dx = heading === undefined ? 0 : Math.sin(heading) * 62;
  const dz = heading === undefined ? 0 : -Math.cos(heading) * 62;
  return items
    .map(({ id, bounds, resident }) => {
      const d = distance(bounds, x, z);
      const ahead = distance(bounds, x + dx, z + dz);
      const score = Math.min(d, ahead + 30) - (resident ? 20 : 0);
      return { id, score, enabled: resident || zoom >= 18 };
    })
    .filter((c) => c.enabled && c.score < 110)
    .sort((a, b) => a.score - b.score)
    .slice(0, slots)
    .map((c) => c.id);
}

// Count only consecutive busy frames. MapLibre is event driven and can
// legitimately wait many seconds for another GPS update while stationary.
export function detailBudget(
  hardware: number,
  memory: number | undefined,
  saveData: boolean,
) {
  let limit = saveData
    ? 0
    : hardware <= 2 || (memory !== undefined && memory <= 2)
      ? 1
      : hardware <= 4 || (memory !== undefined && memory <= 4)
        ? 2
        : 3;
  let last = 0,
    slow = 0;
  return (now: number) => {
    const dt = now - last;
    last = now;
    slow = dt > 150 ? 0 : Math.max(0, slow + (dt > 35 ? 1 : -1));
    if (slow >= 24 && limit > 0) {
      limit--;
      slow = 0;
    }
    return limit;
  };
}

// Use render times instead of a hardware guess. Ignore background pauses,
// idle maps and one-off stalls. At most one resize during an inspection,
// so the camera cannot oscillate between two resolutions.
export function cameraResolution(shortSide: number, native: number) {
  const initial = Math.min(
    native,
    shortSide <= 375 ? 1.75 : shortSide <= 500 ? 2 : native,
  );
  let previous: number | undefined,
    count = 0,
    elapsed = 0,
    ratio = initial;
  function sample(now: number) {
    const dt = previous === undefined ? 0 : now - previous;
    previous = now;
    if (dt <= 0 || dt >= 150) {
      count = elapsed = 0;
    } else {
      elapsed += Math.min(dt, 75);
      if (++count >= 20) {
        if (elapsed > count * 36 && shortSide <= 500)
          ratio = Math.min(initial, 1.5);
        count = elapsed = 0;
      }
    }
    return ratio;
  }
  return { initial, sample };
}
