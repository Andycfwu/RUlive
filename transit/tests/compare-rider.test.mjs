import test from "node:test";
import assert from "node:assert/strict";
import { align, compare, offset } from "../scripts/compare-rider.mjs";

const at = "2026-01-01T00:00:00Z",
  t = Date.parse(at) / 1000,
  minute = "2026-01-01T00:01:00Z";
const version = "a".repeat(64),
  vehicle = { route: "R", label: "7", id: "A", time: t - 10, point: [-74, 40] };
const call = { ...vehicle, stop: "1", at: t + 119, trip: "abc:1" };
function sample() {
  return {
    time: t - 1,
    gps: { version, timestamp: t - 10, buses: [vehicle] },
    boards: { 1: { version, timestamp: t - 10, arrivals: [call] } },
  };
}
const input = {
  at,
  route: "R",
  center: vehicle.point,
  zoom: 13,
  markers: [["7", 0, 0]],
  etas: [["1", "#7", minute]],
};

test("match by route, vehicle and stop, including repeated future visits", () => {
  const s = sample();
  s.boards[1].arrivals.unshift(
    { ...call, at: t + 300 },
    { ...call, at: t + 2, route: "Z" },
    { ...call, at: t + 2, stop: "2" },
  );
  const result = compare([s], input);
  assert.equal(result.locations[0].approxMeters, 0);
  assert.equal(result.arrivals[0].minuteDelta, 0);
  assert.equal(result.arrivals[0].secondsFromMinuteStart, 59);
});
test("report minute mismatch without nearest-time guessing", () => {
  const s = sample();
  s.boards[1].arrivals = [{ ...call, at: t + 120 }];
  assert.equal(compare([s], input).arrivals[0].minuteDelta, 1);
  s.boards[1].arrivals = [{ ...call, at: t + 59 }];
  assert.equal(compare([s], input).arrivals[0].minuteDelta, -1);
});
test("refuse stale, future, unpaired and synthetic samples", () => {
  for (const change of [
    (s) => (s.time = t + 1),
    (s) => (s.time = t - 7),
    (s) => (s.gps.timestamp = t - 90),
    (s) => (s.gps.version = "synthetic"),
    (s) => (s.boards[1].version = "b".repeat(64)),
    (s) => (s.boards[1].timestamp = t - 100),
  ]) {
    const s = sample();
    change(s);
    assert.throws(() => compare([s], input));
  }
});
test("ambiguous ride references and fleet labels are excluded", () => {
  const s = sample();
  s.gps.buses.push({ ...vehicle, id: "B" });
  s.boards[1].arrivals.push({ ...call, id: "B", trip: "abc:2" });
  assert.equal(compare([s], input).locations[0].matches, 2);
  for (const key of ["#7", "ABC"])
    assert.equal(
      compare([s], { ...input, etas: [["1", key, minute]] }).arrivals[0]
        .matches,
      2,
    );
});
test("stale rows and past calls are not matches", () => {
  const s = sample();
  s.gps.buses = [{ ...vehicle, time: t - 91 }];
  s.boards[1].arrivals = [
    { ...call, time: t - 91 },
    { ...call, at: t },
  ];
  const r = compare([s], input);
  assert.equal(r.locations[0].matches, 0);
  assert.equal(r.arrivals[0].matches, 0);
});
test("map calibration fits stops only and rejects inconsistent landmarks", () => {
  const stops = [
    [0, 0, 5, 8],
    [10, 0, 25, 8],
    [0, 10, 5, 28],
  ];
  const { distances } = align(
    stops,
    [
      [5, 5, 15, 18],
      [5, 5, 18, 22],
    ],
    13,
    40.5,
  );
  assert.deepEqual(distances, [0, 73]);
  assert.throws(() =>
    align([...stops, [2, 5, 88, 99]], [[5, 5, 15, 18]], 13, 40.5),
  );
  const [east, north] = offset([-73.99, 40.01], [-74, 40], 13);
  assert.ok(east > 0 && north < 0);
});
