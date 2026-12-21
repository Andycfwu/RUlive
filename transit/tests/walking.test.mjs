import test from "node:test";
import assert from "node:assert/strict";
import { WalkRouter } from "../core/walking.ts";
const fixture = () => ({
  schema: 1,
  source: {},
  buildings: [],
  stops: {},
  points: [
    [-74.45, 40.5],
    [-74.4499, 40.5],
    [-74.4498, 40.5],
    [-74.4497, 40.5],
    [-74.4496, 40.5],
  ],
  edges: [
    0, 2, 16000, 3, 0, 1, 10000, 1, 1, 2, 10000, 1, 2, 3, 9000, 4, 3, 4, 9000,
    4,
  ],
});
const anchor = (node) => ({ node, gap: 0, point: fixture().points[node] });
test("browser walking routes optimize time, merge crossing edges and respect direction", () => {
  const r = new WalkRouter(fixture());
  const p = r.paths(anchor(0), [anchor(4)]).get(4);
  assert.deepEqual(p, r.paths(anchor(4), [anchor(0), anchor(1)], true).get(0));
  assert.deepEqual(p.points, fixture().points);
  assert.equal(p.metres, 38);
  assert.equal(p.seconds, 29);
  assert.equal(p.crossings, 1);
  assert.equal(p.steps, false);
  assert.equal(r.paths(anchor(4), [anchor(0)]).size, 0);
  assert.equal(r.paths(anchor(0), [anchor(4)], false, 20).size, 0);
  assert.equal(r.paths(anchor(3), [anchor(3)]).get(3).seconds, 0);
});
test("GPS projects onto a permitted segment without jumping to the opposite endpoint", () => {
  const data = fixture();
  data.edges = [0, 1, 10000, 0];
  const r = new WalkRouter(data);
  const fix = { point: [-74.44995, 40.50002], accuracy: 10 };
  const p = r.paths(fix, [anchor(0), anchor(1)]);
  assert.equal(p.has(0), false);
  assert.equal(p.get(1).metres, 5);
  assert.equal(p.get(1).startGap, 3);
  assert.equal(p.get(1).points[0][1], 40.5);
  assert.equal(r.paths({ ...fix, accuracy: 80 }, [anchor(1)]).size, 0);
  assert.equal(
    r.paths({ ...fix, point: [-74.44995, 40.51] }, [anchor(1)]).size,
    0,
  );
});
test("do not consume review geometry or mismatched platform data", () => {
  const data = fixture();
  data.stops["10"] = { ...anchor(0), name: "Hall", shared: true };
  const r = new WalkRouter(data);
  const stop = { id: "10", name: "Hall", point: data.points[0] };
  assert.equal(r.platform(stop).node, 0);
  assert.equal(r.platform({ ...stop, name: "South" }), undefined);
  assert.equal(r.platform({ ...stop, point: [-74.458, 40.5] }), undefined);
  assert.throws(
    () => new WalkRouter({ ...data, source: { reviewOnly: true } }),
  );
  assert.throws(() => new WalkRouter({ ...data, edges: [0, -1, 1400, 1] }));
});
