import { pathFor } from "../app/geometry.ts";
import test from "node:test";
import assert from "node:assert/strict";
import { endTime, position, updateMotion, roadPose } from "../app/motion.ts";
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

const straight = [pt(0, 0), pt(1500, 0)];
const context = { age: 4, stops: [straight[1]] };
function series(xs, path = straight, options = context) {
  let m;
  return xs.map((x, i) => {
    m = updateMotion(m, fix(pt(x, 0), 100 + i * 15), path, i * 15000, options);
    return m;
  });
}
test("three fresh consistent fixes allow a bounded visual estimate that expires", () => {
  const [a, b, c, d] = series([0, 150, 300, 450]);
  assert.ok(!a.prediction && !b.prediction);
  assert.equal(c.prediction.meters, 45);
  assert.equal(c.prediction.duration, 6000);
  assert.equal(endTime(c), c.start + c.duration + 6000);
  at(c, c.start + c.duration, pt(300, 0));
  at(c, endTime(c) - 3000, pt(322.5, 0));
  at(c, endTime(c), pt(345, 0));
  at(c, 45000, pt(345, 0));
  at(c, 51000, pt(300, 0));
  at(c, Infinity, pt(300, 0));
  assert.deepEqual(c.report.point, pt(300, 0));
  at(d, 45000, pt(345, 0));
  assert.equal(d.speed, 10);
  at(d, endTime(d), pt(495, 0));
  assert.equal(updateMotion(c, c.report, straight, 40000, context), c);
});
test("uses the slower speed and clips at stops, bends and route ends", () => {
  const slower = series([0, 150, 240])[2];
  assert.ok(Math.abs(slower.prediction.meters - 27) < 0.01);
  const stop = series([0, 150, 300], straight, {
    age: 4,
    stops: [pt(340, 0)],
  })[2];
  at(stop, endTime(stop), pt(315, 0));
  const bend = series([0, 150, 300], [pt(0, 0), pt(310, 0), pt(310, 120)])[2];
  at(bend, endTime(bend), pt(310, 35));
  const end = series([0, 150, 300], [pt(0, 0), pt(320, 0)])[2];
  at(end, endTime(end), pt(320, 0));
  const old = series([0, 150, 300], straight, { ...context, age: 10 })[2];
  assert.ok(endTime(old) <= 35000);
});
test("uncertain, stale, ambiguous, slow and stopping buses do not project", () => {
  for (const options of [
    { age: -1 },
    { age: 11 },
    { age: NaN },
    { stops: [] },
    { stops: [pt(320, 0)] },
  ]) {
    assert.equal(
      series([0, 150, 300], straight, { ...context, ...options })[2].prediction,
      undefined,
    );
  }
  for (const xs of [
    [0, 30, 60],
    [0, 150, 180],
    [0, 120, 400],
    [0, 150, 150],
    [0, 400, 800],
  ]) {
    assert.equal(series(xs)[2].prediction, undefined);
  }
  const overlap = [pt(0, 0), pt(800, 0), pt(0, 0)];
  assert.equal(series([0, 150, 300], overlap)[2].prediction, undefined);
  const b = series([0, 150])[1];
  for (const change of [
    { pattern: 1 },
    { route: "B" },
    { id: "2" },
    { point: pt(300, 24) },
    { time: 140 },
  ]) {
    const m = updateMotion(
      b,
      { ...fix(pt(300, 0), 130), ...change },
      straight,
      30000,
      context,
    );
    assert.equal(m.prediction, undefined);
  }
});
test("a stop or slower report corrects from the displayed estimate without a jump", () => {
  const c = series([0, 150, 300])[2];
  for (const x of [300, 315]) {
    const m = updateMotion(c, fix(pt(x, 0), 145), straight, 45000, context);
    at(m, 45000, pt(345, 0));
    at(m, 45500, pt(x, 0));
    assert.equal(m.prediction, undefined);
  }
});

test("loop projections stop before wrapping and cannot restart on a duplicate fix", () => {
  const loop = [pt(320, 0), pt(320, 300), pt(0, 300), pt(0, 0), pt(320, 0)];
  const m = series([20, 160, 300], loop)[2];
  assert.ok(m.prediction);
  at(m, endTime(m), pt(320, 0));
  const repeat = updateMotion(m, m.report, loop, 60000, context);
  at(repeat, 60000, pt(300, 0));
  const seam = updateMotion(m, fix(pt(320, 115), 145), loop, 45000, context);
  assert.equal(seam.prediction, undefined);
  at(seam, 48000, pt(320, 115));
});

test("a stale first observation cannot qualify a three-fix prediction", () => {
  let m = updateMotion(undefined, fix(pt(0, 0), 100), straight, 0, {
    ...context,
    age: 12,
  });
  m = updateMotion(m, fix(pt(150, 0), 115), straight, 15000, context);
  m = updateMotion(m, fix(pt(300, 0), 130), straight, 30000, context);
  assert.equal(m.prediction, undefined);
  m = updateMotion(m, fix(pt(450, 0), 145), straight, 45000, context);
  assert.ok(m.prediction);
});

test("LX axle direction follows the same motion clock around corners and off route", () => {
  const m = updateMotion(start, fix(pt(100, 100), 115), road, 15000);
  assert.equal(roadPose(m, 15000).bearing, Math.PI / 2);
  assert.equal(roadPose(m, Infinity).bearing, 0);
  assert.equal(roadPose(m, Infinity).meters, 200);
  const turn = updateMotion(undefined, fix(pt(100, 0), 100), road, 0);
  assert.ok(Math.abs(roadPose(turn, 0).bearing - Math.PI / 4) < 0.001);
  assert.equal(
    roadPose(updateMotion(m, fix(pt(600, 500), 130), road, 30000), 30000),
    null,
  );
});
test("heading straddles a loop seam and drops degenerate matches", () => {
  const loop = [pt(0, 0), pt(60, 0), pt(60, 60), pt(0, 60), pt(0, 0)];
  const m = updateMotion(undefined, fix(loop[0], 100), loop, 0);
  assert.ok(Math.abs(roadPose(m, 0).bearing - (3 * Math.PI) / 4) < 0.001);
  assert.equal(
    roadPose(
      updateMotion(
        undefined,
        fix(pt(60, 0), 100),
        [pt(0, 0), pt(60, 0), pt(0, 0)],
        0,
      ),
      0,
    ),
    null,
  );
});

test("every imported bus pattern supports a finite 3D heading on its path", () => {
  for (const route of routes)
    for (const [pattern, shape] of route.patterns.entries()) {
      const line = pathFor(shape.path);
      const point = line[Math.floor(line.length / 2)];
      const report = { ...fix(point, 100), route: route.id, pattern };
      const pose = roadPose(updateMotion(undefined, report, line, 0), 0);
      assert.ok(
        Number.isFinite(pose?.bearing),
        route.id + " pattern " + pattern,
      );
    }
});

test("a changed fleet label on the same tracker starts at its new fix", () => {
  const first = updateMotion(
    undefined,
    { ...fix(road[0], 100), label: "4057" },
    road,
    0,
  );
  const next = updateMotion(
    first,
    { ...fix(road[1], 115), label: "4058" },
    road,
    15000,
  );
  assert.equal(next.duration, 0);
  at(next, 15000, road[1]);
});
