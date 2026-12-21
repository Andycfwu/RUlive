import { pathFor } from "../app/geometry.ts";
import test from "node:test";
import assert from "node:assert/strict";
import { position, updateMotion } from "../app/motion.ts";
import { routes, distance } from "../app/network.ts";
const pt = (x, y) => [x / 84500, y / 111100];
const road = [pt(0, 0), pt(20, 0), pt(100, 0), pt(100, 0), pt(100, 100)];
const fix = (point, time) => ({
  point,
  time,
  route: "LX",
  pattern: 0,
  id: "1",
});
const at = (m, t, p) =>
  assert.ok(distance(position(m, t), p) < 0.01, JSON.stringify(position(m, t)));
const start = updateMotion(undefined, fix(road[0], 100), road, 0);
test("follows the turn by distance, stops at the latest report and never extrapolates", () => {
  const m = updateMotion(start, fix(pt(102, 100), 115), road, 15000);
  at(m, 15000, pt(0, 0));
  assert.ok(m.duration > 0 && m.duration <= 3000);
  at(m, 15000 + m.duration / 4, pt(59.375, 0));
  at(m, 15000 + m.duration / 2, pt(100, 25));
  at(m, 18000, pt(100, 100));
  at(m, 90000, pt(100, 100));
  assert.equal(updateMotion(m, fix(road[0], 114), road, 16000), m);
});
test("re-targets from the displayed point without rewinding", () => {
  const m = updateMotion(start, fix(pt(100, 0), 115), road, 15000);
  const now = 15000 + m.duration / 2;
  const n = updateMotion(m, fix(pt(100, 80), 125), road, now);
  assert.ok(n.duration > 0);
  at(n, now, pt(62.5, 0));
  at(n, now + 3000, pt(100, 80));
});
test("GPS drift holds still, gaps, changed trips, reversals and off-road points reset", () => {
  at(updateMotion(start, fix(pt(2, 2), 115), road, 15000), 20000, pt(0, 0));
  const reset = updateMotion(start, fix(pt(100, 100), 160), road, 60000);
  assert.equal(reset.duration, 0);
  assert.equal(
    updateMotion(reset, fix(pt(30, 0), 175), road, 75000).duration,
    0,
  );
  assert.equal(
    updateMotion(start, fix(pt(100, 0), 101), road, 1000).duration,
    0,
  );
  assert.equal(
    updateMotion(start, fix(pt(100, 0), 115), road.slice(), 15000).duration,
    0,
  );
  const away = updateMotion(start, fix(pt(-90, -90), 115), road, 15000);
  at(away, 15000, pt(-90, -90));
});
test("crosses a closed loop seam in the forward direction", () => {
  const line = [...road, pt(0, 100), pt(0, 0)];
  const a = updateMotion(undefined, fix(pt(0, 50), 100), line, 0);
  const b = updateMotion(a, fix(pt(50, 0), 115), line, 15000);
  at(b, 15000 + b.duration / 2, pt(12.5, 0));
  at(b, 30000, pt(50, 0));
});
test("resolves an overlapping return segment from the next observation", () => {
  const line = [pt(0, 0), pt(500, 0), pt(0, 0)];
  const a = updateMotion(undefined, fix(pt(150, 0), 100), line, 0);
  const b = updateMotion(a, fix(pt(50, 0), 115), line, 15000);
  at(b, 15000 + b.duration / 2, pt(87.5, 0));
});
test("actual Rutgers shapes keep ordinary forward updates on their trip pattern", () => {
  for (const route of routes)
    for (const pattern of route.patterns) {
      const line = pathFor(pattern.path);
      const j = line.findIndex((p) => distance(p, line[0]) > 70);
      assert.ok(j > 0);
      const a = updateMotion(undefined, fix(line[0], 100), line, 0);
      const b = updateMotion(a, fix(line[j], 115), line, 15000);
      assert.ok(b.duration > 0, route.id);
      at(b, 18000, line[j]);
    }
});

test("bounds catch-up without a rewind or prediction beyond GPS", () => {
  const line = [pt(0, 0), pt(1000, 0)];
  const first = updateMotion(undefined, fix(line[0], 100), line, 0);
  const move = (x, seconds = 15) =>
    updateMotion(first, fix(pt(x, 0), 100 + seconds), line, 5000);
  const long = move(400);
  assert.equal(long.duration, 3000);
  assert.ok(move(10).duration < move(100).duration);
  assert.ok(move(45, 1).duration <= 1000);
  let prior = 0;
  for (let ms = 0; ms <= 4000; ms += 10) {
    const x = position(long, 5000 + ms)[0] * 84500;
    assert.ok(x >= prior && x <= 400.001);
    prior = x;
  }
  at(long, Infinity, pt(400, 0));
  at(long, 8000, pt(400, 0));
  assert.equal(updateMotion(long, fix(pt(400, 0), 115), line, 6000), long);
  const drift = updateMotion(long, fix(pt(401, 0), 116), line, 6000);
  assert.equal(drift.start, long.start);
  at(drift, 8000, pt(400, 0));
});

test("15-second moving reports spend less time behind the latest GPS fix", () => {
  const line = [pt(0, 0), pt(1000, 0)];
  const initial = updateMotion(undefined, fix(line[0], 100), line, 0);
  for (const meters of [10, 50, 150, 300]) {
    const target = pt(meters, 0);
    const m = updateMotion(initial, fix(target, 115), line, 15000);
    let lag = 0,
      baseline = 0;
    for (let ms = 0; ms < 15000; ms += 50) {
      lag += distance(position(m, 15000 + ms), target);
      // Previous renderer traversed the whole segment linearly in 15 s.
      baseline += distance(pt((meters * ms) / 15000, 0), target);
    }
    assert.ok(m.duration > 0);
    assert.ok(lag < 0.2 * baseline);
  }
});
