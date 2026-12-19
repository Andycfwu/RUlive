import test from "node:test";
import assert from "node:assert/strict";
import {
  stops,
  routes,
  locateStop,
  boardingStop,
  nearbyStops,
  serviceRoutes,
  distanceLabel,
} from "../app/network.ts";
const weekday = serviceRoutes(new Date("2026-12-18T17:00:00Z"), true);
test("all five campuses resolve to a scheduled stop, with weekend substitutions", () => {
  for (const i of [0, 4, 14, 20, 24]) {
    assert.equal(locateStop(stops[i].point, 5, weekday), i);
    assert.equal(nearbyStops(stops[i].point, weekday)[0].i, i);
  }
  const weekend = serviceRoutes(new Date("2026-12-19T17:00:00Z"), true);
  assert.equal(locateStop(stops[3].point, 5, weekend), 0);
  assert.equal(locateStop(stops[3].point, 5, weekday), 3);
  assert.equal(distanceLabel(12), "10 m");
  assert.equal(distanceLabel(1130), "1.1 km");
});
test("ignore coarse or distant fixes and stabilize neighboring stops", () => {
  assert.equal(locateStop(stops[4].point, 500, weekday), null);
  assert.equal(locateStop([-74, 40], 10, weekday), null);
  assert.equal(locateStop(stops[7].point, 8, weekday, 6), 6);
  assert.equal(locateStop(stops[4].point, 8, weekday, 6), 4);
});
test("route choice stays on campus and respects stop membership", () => {
  const bl = routes.find((r) => r.id === "BL");
  assert.equal(boardingStop(stops[0].point, 0, bl), 3);
  const lx = routes.find((r) => r.id === "LX");
  assert.equal(boardingStop(stops[14].point, 0, lx), 2);
});
