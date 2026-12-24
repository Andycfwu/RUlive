import { pathFor } from "../app/geometry.ts";
import { seasonal } from "../core/season.ts";
import test from "node:test";
import assert from "node:assert/strict";
import {
  arrivals,
  eta,
  localRoutes,
  serviceRoutes,
  distance,
  nearest,
  routes,
  stops,
  campuses,
} from "../app/network.ts";
test("each campus has a usable default stop", () => {
  for (const i of campuses.keys()) {
    const stop = stops.findIndex((s) => s.campus === i);
    assert.ok(localRoutes(i).some((r) => r.ids.includes(stop)));
  }
});
test("campus routes differ from Plaza departures", () => {
  const local = localRoutes(0, serviceRoutes(new Date("2026-12-18T17:00:00Z")));
  assert.deepEqual(
    local.map((r) => r.id),
    ["LX", "B", "BL", "REXL"],
  );
  assert.deepEqual(
    local.filter((r) => r.ids.includes(0)).map((r) => r.id),
    ["LX", "B", "REXL"],
  );
});
test("pin and alternative for routes that skip Plaza", () => {
  const bl = routes.find((r) => r.id === "BL");
  assert.equal(bl.ids.includes(0), false);
  assert.equal(nearest(stops[0].point, bl.ids), 3);
});

test("Rutgers snapshot covers all local routes and stops with valid shapes", () => {
  assert.equal(routes.filter((r) => !seasonal(r.id)).length, 15);
  assert.equal(new Set(stops.map((s) => s.id)).size, 27);
  assert.deepEqual(stops[0].point, [-74.438584, 40.525106]);
  for (const r of routes) {
    assert.ok(r.gtfsId);
    assert.deepEqual(new Set(r.patterns[0].ids), new Set(r.ids));
    for (const pattern of r.patterns) {
      const shape = pathFor(pattern.path);
      for (const i of pattern.ids)
        assert.ok(
          shape.some((p) => distance(p, stops[i].point) < 60),
          r.id + " " + stops[i].name,
        );
    }
  }
});
test("LX keeps the terminal repeat and scheduled stop order", () => {
  const lx = routes.find((r) => r.id === "LX");
  assert.deepEqual(
    lx.patterns[0].ids.map((i) => stops[i].id),
    ["10029", "10065", "10035", "27767", "10038", "10071", "10029"],
  );
});
test("Eastern service dates handle overnight, weekend and holiday switches", () => {
  const list = (date) =>
    localRoutes(0, serviceRoutes(new Date(date))).map((r) => r.id);
  assert.deepEqual(list("2026-12-19T06:30Z"), ["LX", "BL"]);
  assert.deepEqual(list("2026-12-19T17:00Z"), ["WKND1", "WKND2"]);
  assert.deepEqual(list("2026-12-25T17:00Z"), ["All Campus"]);
  assert.deepEqual(list("2030-12-25T17:00Z"), []);
});

test(
  "break loops respect Eastern transitions, holiday exceptions and all five campuses",
  {
    skip: !routes.some((r) => r.id === "Winter 1"),
  },
  () => {
    const list = (date) => serviceRoutes(new Date(date)).map((r) => r.id);
    assert.deepEqual(list("2026-12-23T11:15Z"), ["WKND1", "WKND2"]);
    for (const date of [
      "2026-12-23T17:00Z",
      "2026-12-24T17:00Z",
      "2027-01-04T17:00Z",
    ]) {
      const active = serviceRoutes(new Date(date));
      for (const campus of campuses.keys())
        assert.deepEqual(
          localRoutes(campus, active).map((r) => r.id),
          ["Winter 1", "Winter 2"],
        );
    }
    assert.deepEqual(list("2026-12-24T00:45Z"), ["Winter 1"]);
    assert.deepEqual(list("2026-12-25T05:30Z"), ["All Campus"]);
    assert.ok(list("2027-01-19T17:00Z").includes("LX"));
  },
);

test("board is scoped to the selected stop and route with no generated times", () => {
  const list = routes.filter((r) => r.id === "LX");
  const row = { route: "LX", stop: "10071", at: 1210 };
  const rows = [
    row,
    { ...row, stop: "10029" },
    { ...row, route: "B" },
    { ...row, at: 999 },
    { ...row, at: 1030 },
  ];
  assert.deepEqual(
    arrivals(list, 0, rows, 1000).map((a) => a.eta),
    ["Due", "3 min"],
  );
  assert.deepEqual(arrivals(list, 0, [], 1000), []);
  assert.equal(eta(1060, 1000), "1 min");
  assert.equal(eta(1000, 1000), "");
});
