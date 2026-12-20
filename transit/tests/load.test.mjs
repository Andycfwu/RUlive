import test from "node:test";
import assert from "node:assert/strict";
import { maximum } from "../scripts/bench-stats.mjs";
import { fixture, p95, passed } from "../scripts/load-profile.mjs";

test("synthetic rider load uses identifiable, current, independent feed snapshots", () => {
  const { buses, arrivals } = fixture(1000);
  assert.equal(new Set(buses.buses.map((b) => b.id)).size, 30);
  assert.equal(arrivals.arrivals.length, 1500);
  assert.ok(
    arrivals.arrivals.every(
      (a) => a.time === 1000 && a.at > 1000 && a.trip.startsWith("synthetic-"),
    ),
  );
  assert.equal(
    arrivals.arrivals.at(-1).trip,
    "synthetic-trip-000000000000000000001499",
  );
  assert.notDeepEqual(buses.buses[0].point, fixture(1015).buses.buses[0].point);
});
test("load gates reject missed frames, disconnects, timeouts and leaks", () => {
  assert.equal(p95([]), null);
  assert.equal(p95(Array.from({ length: 20 }, (_, i) => 20 - i)), 19);
  const pass = {
    riders: 10,
    connected: 10,
    snapshots: 10,
    updates: 60,
    expected: 60,
    errors: 0,
    remaining: 0,
    snapshotP95Ms: 120,
    snapshotMaxMs: 200,
    updateP95Ms: 800,
  };
  assert.ok(passed(pass));
  for (const patch of [
    { connected: 9 },
    { snapshots: 9 },
    { updates: 59 },
    { updates: 61 },
    { errors: 1 },
    { remaining: 1 },
    { snapshotP95Ms: 2000 },
    { snapshotMaxMs: 2500 },
    { updateP95Ms: 1000 },
    { updateP95Ms: null },
  ]) {
    assert.equal(passed({ ...pass, ...patch }), false);
  }
});

test("summary handles the maximum supported event count without spreading arguments", () => {
  const samples = Array(750 * 121 * 2).fill(21);
  samples[120999] = 412;
  assert.equal(maximum(samples), 412);
  assert.equal(maximum([]), 0);
});
