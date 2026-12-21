import assert from "node:assert/strict";
import test from "node:test";
import { Timetable, nextExpiry } from "../core/timetable.ts";
import {
  eastern,
  serviceStart,
  dayCode,
  localInstant,
  parseMinute,
  clock,
} from "../core/campusTime.ts";
const day = Date.parse("2026-12-18") / 86400000;
const base = serviceStart(day);
const routes = [{ id: "LX", patterns: [{ ids: [0, 1, 0] }] }],
  stops = [{ id: "a" }, { id: "b" }];
const data = {
  schema: 1,
  version: "ok",
  days: [[day, day + 1]],
  runs: [
    [
      "x",
      0,
      0,
      0,
      [1, 86400, 86420, 3, 2, 87000, 87000, 3, 3, 87600, 87600, 2],
    ],
  ],
};
const now = base + 86310;
const run = (d = data) => new Timetable(d, "ok", routes, stops);
const service = (feed = {}) =>
  run().service(now, now + 3600, now, {
    version: "ok",
    updates: [],
    notices: [],
    timestamp: now,
    now,
    ...feed,
  });
test("Eastern clocks use the GTFS noon reference, reject the DST gap and keep the first fall hour", () => {
  const spring = Date.parse("2027-03-14") / 86400000,
    fall = Date.parse("2027-11-07") / 86400000;
  assert.equal(serviceStart(spring), Date.parse("2027-03-14T04:00:00Z") / 1000);
  assert.equal(serviceStart(fall), Date.parse("2027-11-07T05:00:00Z") / 1000);
  assert.equal(localInstant(spring, 150), undefined);
  assert.equal(
    localInstant(fall, 90),
    Date.parse("2027-11-07T05:30:00Z") / 1000,
  );
  assert.equal(eastern(serviceStart(spring)).day, spring - 1);
  assert.equal(clock(base), "12:00 AM");
  assert.equal(parseMinute("23:59"), 1439);
  assert.equal(parseMinute("24:00"), undefined);
});
test("overnight runs use the previous service day and explicit pickup restrictions", () => {
  const [r] = run().service(now + 100, now + 1800, now).runs;
  assert.equal(r.date, "20261218");
  assert.equal(r.calls[0].board, base + 86420);
  assert.equal(r.calls[2].pickup, false);
  assert.equal(r.calls[2].drop, true);
  const outside = run().service(now + 4 * 86400, now + 5 * 86400, now);
  assert.equal(outside.covered, false);
  assert.equal(outside.runs.length, 0);
  assert.throws(() => run({ ...data, version: "other" }));
  assert.throws(() =>
    run({
      ...data,
      runs: [["x", 0, 0, 0, [2, 10, 20, 3, 1, 20, 30, 3, 4, 50, 50, 1]]],
    }),
  );
});
test("match predictions by service day and visit, propagate only a labeled downstream estimate", () => {
  const s = service({
    updates: [["x", "20261218", [0, 1, now + 180, now, 0, 3, now + 1420, now]]],
  });
  const [a, b, c] = s.runs[0].calls;
  assert.equal(a.basis, "predicted");
  assert.equal(a.board, now + 180);
  assert.equal(b.basis, "estimated");
  assert.equal(b.arrival, base + 87090);
  assert.equal(b.board, base + 87000);
  assert.equal(c.arrival, now + 1420);
  assert.equal(c.basis, "predicted");
});
test("discard stale observations, date mismatches, repeated unsequenced calls and wrong schedules", () => {
  const updates = [
    [
      "x",
      null,
      [0, -1, now + 500, now, 1, 2, now + 300, now - 90, 1, 4, now + 300, now],
    ],
    ["x", dayCode(day + 1), [1, 2, now + 1000, now]],
  ];
  assert.ok(
    service({ updates }).runs[0].calls.every((c) => c.basis === "scheduled"),
  );
  const live = [["x", null, [1, -1, now + 820, now]]];
  assert.equal(service({ updates: live }).runs[0].calls[1].basis, "predicted");
  for (const feed of [
    { timestamp: now - 90 },
    { version: "wrong" },
    { timestamp: now + 16 },
  ]) {
    const s = service({ updates: live, ...feed });
    assert.equal(s.fresh, false);
    assert.equal(s.runs[0].calls[1].basis, "scheduled");
  }
});
test("a canceled trip or skipped visit cannot be silently restored from the timetable", () => {
  const n = { kind: "canceled", trip: "x", pattern: 0, route: "LX", time: now };
  const s = service({ notices: [n] });
  assert.equal(s.runs.length, 0);
  assert.equal(s.changes[0].kind, "canceled");
  const skipped = service({
    notices: [{ ...n, kind: "skipped", stop: "a", sequence: 3 }],
  });
  const [a, , c] = skipped.runs[0].calls;
  assert.equal(a.pickup, true);
  assert.equal(c.drop, false);
  assert.deepEqual(skipped.changes[0].stops, [0]);
  for (const override of [
    { serviceDate: "20261219" },
    { time: now - 90 },
    { route: "B" },
  ])
    assert.equal(service({ notices: [{ ...n, ...override }] }).runs.length, 1);
});

test("a younger snapshot cannot prolong an older call or service change", () => {
  const feed = {
    timestamp: now - 15,
    notices: [{ time: now - 87 }, { time: now - 200 }, { time: NaN }],
    updates: [
      ["x", null, [0, 1, now + 120, now - 70, 1, 2, now + 300, now - 50]],
    ],
  };
  assert.equal(nextExpiry(feed, now), now + 3);
  assert.equal(nextExpiry(feed, now + 3), now + 20);
  assert.equal(nextExpiry(feed, now + 20), now + 40);
  assert.equal(nextExpiry(feed, now + 40), now + 75);
  assert.equal(nextExpiry(feed, now + 75), undefined);
});
