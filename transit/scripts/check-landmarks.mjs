// Verify exactly the derivative files referenced by the pinned index.
// No directory scan, master models, deployment credentials or transit feeds.
import { execFileSync } from "node:child_process";
import assert from "node:assert/strict";
import { lstatSync, mkdirSync, readFileSync, realpathSync } from "node:fs";
import { resolve } from "node:path";
import { createHash } from "node:crypto";
import {
  decodeLandmarks,
  neighborhood,
  overlapsBuilding,
} from "../app/landmarks.ts";
import { demoOrigin } from "./demo-origin.mjs";

import {
  decodeTerrain,
  decodeCell,
  terrainIndex,
  heightAt,
} from "../app/terrain.ts";

const mode = process.argv[2];
assert([undefined, "--package", "--served"].includes(mode));
const names = [];
let gzipped = 0,
  bytes = 0,
  triangles = 0;
async function load(hash, decode = decodeLandmarks) {
  assert.match(hash, /^[a-f0-9]{64}$/);
  const name = "rulive/" + hash + ".bin";
  names.push(name);
  let raw;
  if (mode === "--served") {
    const result = await fetch(demoOrigin() + "/" + name, {
      redirect: "error",
      signal: AbortSignal.timeout(15000),
      headers: { "Accept-Encoding": "gzip" },
    });
    assert.equal(result.status, 200);
    assert.match(
      result.headers.get("cache-control") ?? "",
      /private.*immutable/,
    );
    assert.equal(
      result.headers.get("cross-origin-resource-policy"),
      "same-origin",
    );
    raw = await result.arrayBuffer();
    // The edge sets gzip_min_length 512. Two tiny boundary cells are
    // below that threshold. Require identity plus the exact length there.
    const encoding = result.headers.get("content-encoding");
    if (raw.byteLength < 512) {
      assert.equal(encoding, null, name);
      assert.equal(
        result.headers.get("content-length"),
        String(raw.byteLength),
        name,
      );
    } else {
      assert.equal(encoding, "gzip", name);
      gzipped++;
    }
  } else {
    const path = resolve("public", name);
    assert.equal(realpathSync(path), path);
    assert(lstatSync(path).isFile());
    const data = readFileSync(path);
    raw = data.buffer.slice(data.byteOffset, data.byteOffset + data.byteLength);
  }
  bytes += raw.byteLength;
  return decode(raw, hash);
}

function bounds(part) {
  const { positions, x, z, indices, colors } = part;
  assert.equal(positions.length, colors.length);
  assert(!indices.some((i) => i >= positions.length / 3));
  triangles += indices.length / 3;
  const b = {
    left: Infinity,
    top: Infinity,
    right: -Infinity,
    bottom: -Infinity,
  };
  for (let i = 0; i < positions.length; i += 3) {
    const east = x + positions[i] / 100,
      south = z + positions[i + 2] / 100;
    assert(east >= -260 && east <= 335 && south >= -85 && south <= 515);
    assert(positions[i + 1] >= -600 && positions[i + 1] < 3600);
    b.left = Math.min(b.left, east);
    b.right = Math.max(b.right, east);
    b.top = Math.min(b.top, south);
    b.bottom = Math.max(b.bottom, south);
  }
  return b;
}
const parts = await load(neighborhood);
assert.deepEqual(
  parts.map((p) => p.id).sort((a, b) => a - b),
  [0, 4145, 4146, 4147, 4153, 4160, 4176, 4177, 4178, 4179, 4181],
);
for (const part of parts) {
  const low = bounds(part);
  if (part.id === 0) {
    assert.equal(part.detail, undefined);
    continue;
  }
  const [high] = await load(part.detail);
  assert.equal(high.id, part.id);
  assert.equal(high.baseMM, part.baseMM);
  assert(Math.abs(high.baseMM) < 3000);
  assert.equal(high.detail, undefined);
  assert(high.indices.length > part.indices.length);
  assert(overlapsBuilding(bounds(high), low), "Misaligned levels " + part.id);
}
assert.equal(new Set(names).size, 11);
const ground = await load(terrainIndex, decodeTerrain);
let groundTriangles = 0;
const categories = new Set();
for (const cell of ground.tiles) {
  const { vertices, indices } = await load(cell.hash, (data) =>
    decodeCell(data, cell),
  );
  assert(!indices.some((i) => i >= vertices.length / 4));
  for (let i = 0; i < vertices.length; i += 4) {
    assert(
      Math.abs(vertices[i]) <= 6600 &&
        Math.abs(vertices[i + 1]) <= 10000 &&
        Math.abs(vertices[i + 2]) <= 6600,
    );
    categories.add(vertices[i + 3]);
  }
  groundTriangles += indices.length / 3;
}
assert.equal(categories.size, 11);
assert(groundTriangles > 470000);
assert.equal(new Set(names).size, 55);
assert(Math.abs(heightAt(ground.road, -31.33, 31.03) - 0.223) < 0.05);
assert.equal(heightAt(ground.road, 134, 154), undefined);
const report = {
  index: neighborhood,
  terrainIndex,
  files: names.length,
  bytes,
  triangles,
  groundTriangles,
};
if (mode === "--served")
  Object.assign(report, { gzipped, identity: names.length - gzipped });
if (mode === "--package") {
  mkdirSync(".preview", { recursive: true });
  const file = ".preview/terrain-" + terrainIndex.slice(0, 12) + ".tar.gz";
  execFileSync("tar", ["-czf", file, "-C", "public", ...names], {
    env: { ...process.env, COPYFILE_DISABLE: "1" },
  });
  const archive = readFileSync(file);
  Object.assign(report, {
    file,
    archiveBytes: archive.length,
    sha256: createHash("sha256").update(archive).digest("hex"),
  });
}
console.log(JSON.stringify(report));
