import test from "node:test";
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { decodeTerrain, decodeCell, heightAt } from "../app/terrain.ts";

test("road heights retain a real zero and never clamp beyond the surveyed grid", () => {
  const grid = {
    size: 2,
    step: 2,
    x: -2,
    z: 4,
    samples: Int16Array.of(0, -100, 200, 300),
  };
  assert.equal(heightAt(grid, -2, 4), 0);
  assert.equal(heightAt(grid, -1, 5), 1);
  assert.equal(heightAt(grid, -1, 4), -0.5);
  assert.equal(heightAt(grid, -2.1, 4), undefined);
  assert.equal(heightAt(grid, NaN, 5), undefined);
  grid.samples[0] = -32768;
  assert.equal(heightAt(grid, -1.9, 4.1), undefined);
  assert.equal(heightAt(grid, -1, 4), -1);
});

test("an incorrect terrain digest or mismatched cell is rejected before upload", async () => {
  const data = new ArrayBuffer(46);
  const header = new DataView(data);
  header.setUint32(0, 0x52554731);
  header.setUint32(8, 3, true);
  header.setUint32(12, 3, true);
  const cell = {
    x: 0,
    z: 0,
    hash: createHash("sha256").update(new Uint8Array(data)).digest("hex"),
  };
  assert.equal((await decodeCell(data, cell)).vertices.length, 12);
  await assert.rejects(
    decodeCell(data, { ...cell, x: 112 }),
    /Invalid terrain cell/,
  );
  await assert.rejects(decodeTerrain(data), /digest/);
  header.setUint32(8, 4, true);
  await assert.rejects(decodeCell(data, cell), /digest/);
});

test("a tile seam keeps both neighbors and respects the working set limit", async () => {
  const { nearbyTiles } = await import("../app/terrain.ts");
  const cells = Array.from({ length: 13 }, (_, i) => ({
    hash: String(i),
    x: i * 112,
    z: 0,
  }));
  const nearby = (x, n) =>
    nearbyTiles(cells, x, 0, 145, new Set(["0"]), n).map((c) => c.hash);
  assert.deepEqual(nearby(56, 2), ["0", "1"]);
  assert.deepEqual(nearby(298, 1), ["3"]);
  assert.equal(nearby(900, 2).length, 2);
  assert.deepEqual(nearby(-400, 9), []);
});

test("each axle follows a graded road, including crossfall and reversed travel", async () => {
  const { roadSupport } = await import("../app/terrain.ts");
  const road = {
    step: 1,
    size: 25,
    x: -12,
    z: -12,
    samples: Int16Array.from(
      { length: 625 },
      (_, i) => 140 + ((i % 25) - 12) * 2 - (Math.floor(i / 25) - 12) * 5,
    ),
  };
  for (const [front, rear] of [
    [3.73, 3.25],
    [2.605, 2.175],
  ]) {
    for (const [bearing, pitch, roll] of [
      [0, 0.05, 0.02],
      [Math.PI / 2, 0.02, -0.05],
      [Math.PI, -0.05, -0.02],
    ]) {
      const r = roadSupport(road, 0, 0, bearing, front, rear);
      assert.equal(r.both, true);
      assert(Math.abs(r.height - 1.4) < 1e-5);
      assert(Math.abs(Math.tan(r.pitch) - pitch) < 1e-5);
      assert(Math.abs(Math.tan(r.roll) - roll) < 1e-5);
    }
  }
  // A possible second deck must not tip the body towards it.
  road.samples.fill(690, 0, 250);
  assert.equal(roadSupport(road, 0, 0, 0, 3.5, 3).both, false);
  road.samples.fill(-32768);
  assert.equal(roadSupport(road, 0, 0, 0, 3.5, 3), undefined);
});

test("incomplete coverage and the edge of a tile set return to the flat map", async () => {
  const { groundWeight } = await import("../app/terrain.ts");
  const f = { x: 2, z: 16, radius: 100, strength: 1, loaded: (x) => x < 5 };
  assert.equal(groundWeight(f, 2, 16), 1);
  assert.equal(groundWeight(f, 6, 16), 0);
  assert.equal(groundWeight(f, 2, 116), 0);
  assert(Math.abs(groundWeight(f, 2, 97) - 0.5) < 1e-8);
});

test("grade follow is frame-rate independent, bounded, and resets on a camera jump", async () => {
  const { followGrade } = await import("../app/terrain.ts");
  const a = followGrade(0, 0.12, 30, false);
  assert(a > 0 && a < 0.12);
  assert(
    Math.abs(
      a - followGrade(followGrade(0, 0.12, 15, false), 0.12, 15, false),
    ) < 1e-6,
  );
  assert(Math.abs(followGrade(0, -0.9, 16, false) + 0.9) <= 0.16001);
  assert.equal(followGrade(0, 2, 16, false), 2);
  assert.equal(followGrade(0, 0.5, 16, true), 0.5);
  assert.equal(followGrade(0, 0.5, 401, false), 0.5);
});

test("the northern and southern coverage edges blend into the standard basemap", async () => {
  const { edgeWeight } = await import("../app/terrain.ts");
  assert.equal(edgeWeight(-31, 31), 1);
  assert.equal(edgeWeight(-198, 248), 1);
  assert.equal(edgeWeight(-198, 105), 0);
  assert.equal(edgeWeight(-198, 165), 0.5);
  assert.equal(edgeWeight(350, 600), 0);
  assert.equal(edgeWeight(325, 522), 0.5);
});

test("a detached view keeps level wheels on covered ground in a pavement gap", async () => {
  const { seatVehicle } = await import("../app/terrain.ts");
  const grid = { x: -4, z: -4, size: 9, step: 1 };
  const frame = {
    x: 0,
    z: 0,
    scale: 1,
    strength: 1,
    radius: 100,
    level: 0.5,
    terrain: {
      grade: { ...grid, samples: new Int16Array(81).fill(170) },
      road: { ...grid, samples: new Int16Array(81).fill(-32768) },
    },
    loaded: () => 1,
  };
  const seat = () => seatVehicle(frame, 1, 0, 0, 3, 3);
  assert.deepEqual(seat(), { height: 1.2, mode: "ground", pitch: 0, roll: 0 });
  frame.terrain.road.samples[41] = 125;
  assert.deepEqual(seat(), {
    height: 0.75,
    mode: "pavement",
    pitch: 0,
    roll: 0,
  });
  frame.terrain.road.samples.fill(125);
  assert.deepEqual(seat(), { height: 0.75, mode: "axles", pitch: 0, roll: 0 });
  frame.loaded = () => 0.5;
  assert.equal(seat().height, 0.375);
  frame.loaded = () => 0;
  assert.equal(seat(), undefined);
});
