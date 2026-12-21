// Run after exporting the ignored index. No network or rider locations.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { gzipSync } from "node:zlib";
import { connect } from "../core/journey.ts";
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

const platforms = schedule.stops.map((s) => router.platform(s));
const areas = ["Livingston", "Busch", "College Ave", "Douglass", "Cook"].map(
  (campus) => ({ campus, total: 0, from: 0, to: 0, alternate: 0 }),
);
for (const b of data.buildings) {
  const c = areas[b.campus];
  c.total++;
  const access = connect(router, platforms, { anchor: b }).inbound;
  const egress = connect(router, platforms, {}, { anchor: b }).outbound;
  if (access.size) c.from++;
  if (egress.size) c.to++;
  if (b.alternate) {
    c.alternate++;
    assert.notEqual(b.node, b.alternate.node);
    assert.equal(router.paths(b, [b.alternate]).size, 0);
    for (const a of access.values()) assert.equal(a.walk.alternateStart, true);
    for (const a of egress.values()) assert.equal(a.walk.alternateEnd, true);
  }
  for (const [stop, a] of access) {
    assert.deepEqual(a.walk.points.at(-1), data.points[platforms[stop].node]);
    assert.equal(a.walk.segments.length + 1, a.walk.points.length);
    assert.ok(a.seconds <= 900);
  }
  for (const [stop, a] of egress) {
    assert.deepEqual(a.walk.points[0], data.points[platforms[stop].node]);
    assert.equal(a.walk.segments.length + 1, a.walk.points.length);
    assert.ok(a.seconds <= 900);
  }
}
console.table(areas);
