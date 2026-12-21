// Run after exporting the ignored index. No network or rider locations.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { gzipSync } from "node:zlib";
import { WalkRouter } from "../core/walking.ts";
import schedule from "../app/gtfs.json" with { type: "json" };

const bytes = readFileSync("public/walking-v1.json");
const data = JSON.parse(bytes);
const begin = performance.now();
const router = new WalkRouter(data);
const indexMs = performance.now() - begin;
const approaches = schedule.stops.flatMap((s) => router.platform(s) ?? []);
assert.equal(
  approaches.length,
  Object.keys(data.stops).length,
  "Stale stop index",
);
assert.equal(
  new Set(data.buildings.map((b) => b.id)).size,
  data.buildings.length,
);
assert.equal(new Set(data.buildings.map((b) => b.campus)).size, 5);
assert.equal(new Set(approaches.map((a) => a.node)).size, approaches.length);
let matched = 0,
  unreachable = 0;
for (const start of approaches) {
  const many = router.paths(start, approaches);
  for (const end of approaches) {
    if (start === end) continue;
    const direct = router.paths(start, [end]).get(end.node);
    const batch = many.get(end.node);
    if (!direct && !batch) {
      unreachable++;
      continue;
    }
    assert.equal(direct?.seconds, batch?.seconds);
    assert.equal(direct?.metres, batch?.metres);
    assert.deepEqual(direct.points[0], data.points[start.node]);
    assert.deepEqual(direct.points.at(-1), data.points[end.node]);
    matched++;
  }
}
assert.ok(matched > 0);
console.log({
  buildings: data.buildings.length,
  approaches: approaches.length,
  bytes: bytes.length,
  gzip: gzipSync(bytes).length,
  indexMs,
  matched,
  unreachable,
});
