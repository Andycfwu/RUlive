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
