// Offline reference replay. Pass an alternate staged import folder to check another review snapshot.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { decode } from "@googlemaps/polyline-codec/dist/index.esm.js";
import { WalkRouter } from "../core/walking.ts";
import { Timetable } from "../core/timetable.ts";
import { alignShape, section } from "../core/directions.ts";
import {
  connect,
  journeys,
  boardingBuffer,
  transferBuffer,
  horizon,
} from "../core/journey.ts";
const dir = process.argv[2] ?? ".";
const read = (path) => JSON.parse(readFileSync(path, "utf8"));
const { sha256, network, stops } = read(dir + "/app/gtfs.json");
const geometry = read(dir + "/app/geometry.json");
const timetable = new Timetable(
  read(dir + "/public/timetable-v1.json"),
  sha256,
  network,
  stops,
);
const router = new WalkRouter(read("public/walking-v1.json"));
const platforms = stops.map((s) => router.platform(s));
const place = (stop) => ({ stop, anchor: platforms[stop] });
const patterns = new Map();
let maxGap = 0;
for (const route of network) {
  for (const [i, variant] of route.patterns.entries()) {
    const line = decode(geometry[variant.path], 5).map(([lat, lon]) => [
      lon,
      lat,
    ]);
    const cuts = alignShape(
      line,
      variant.ids.map((n) => stops[n].point),
    );
    assert.ok(cuts, route.id + " shape " + i);
    maxGap = Math.max(maxGap, ...cuts.map((c) => c.gap));
    patterns.set(route.id + "/" + i, { line, cuts });
  }
}
console.log({
  patterns: patterns.size,
  maxGap,
  platforms: platforms.filter(Boolean).length,
});
const samples = process.argv.slice(3);
const profiles = (
  samples.length
    ? samples
    : ["2026-12-18T17:00:00Z", "2026-12-19T17:00:00Z", "2026-12-19T06:00:00Z"]
).map((iso) => {
  const start = Date.parse(iso) / 1000,
    end = start + horizon;
  const service = timetable.service(start, end, start);
  assert.ok(
    service.runs.length > 0,
    "Choose a date with scheduled service for this snapshot",
  );
  return {
    start,
    end,
    service,
    counts: { iso, noRoute: 0, walk: 0, direct: 0, transfer: 0 },
    campuses: new Set(),
    timings: [],
  };
});
for (const [a, stop] of stops.entries()) {
  for (const [b, dest] of stops.entries()) {
    if (a === b) continue;
    const began = performance.now();
    const graph = connect(router, platforms, place(a), place(b));
    const ms = performance.now() - began;
    for (const { start, end, service, counts, campuses, timings } of profiles) {
      const t0 = performance.now();
      const { best, rides } = journeys(service, graph, start, end);
      timings.push(performance.now() - t0 + ms);
      if (!best) {
        counts.noRoute++;
        continue;
      }
      if (!best.legs.length) counts.walk++;
      else if (best.legs.length === 1) counts.direct++;
      else counts.transfer++;
      campuses.add(stop.campus);
      campuses.add(dest.campus);
      for (const plan of rides) {
        assert.ok(plan.legs.length <= 2);
        assert.ok(plan.leave >= start && plan.arrive <= end);
        assert.equal(
          plan.legs[0].from.board,
          plan.leave + plan.before.seconds + boardingBuffer,
        );
        assert.equal(
          plan.legs.at(-1).to.arrival + plan.after.seconds,
          plan.arrive,
        );
        let previous;
        for (const { run, from, to } of plan.legs) {
          if (previous) {
            assert.equal(from.stop, previous.stop);
            assert.ok(from.board >= previous.arrival + transferBuffer);
          }
          assert.ok(
            from.pickup &&
              to.drop &&
              from.order < to.order &&
              from.board < to.arrival,
          );
          const { line, cuts } = patterns.get(run.route + "/" + run.pattern);
          assert.ok(
            section(line, cuts[from.order], cuts[to.order]).length >= 2,
          );
          previous = to;
        }
      }
    }
  }
}
for (const { counts, service, campuses, timings } of profiles) {
  assert.equal(timings.length, stops.length * (stops.length - 1));
  timings.sort((a, b) => a - b);
  console.log({
    ...counts,
    runs: service.runs.length,
    areas: campuses.size,
    p95ms: timings[Math.floor(timings.length * 0.95)].toFixed(2),
  });
}

// Exercise an actual building on each campus in both time modes. The
// timetable can legitimately lack service, so check feasibility agreement
// and direction of every path separately from the number of matches.
const landmarks = [
  "Rutgers Business School",
  "Busch Student Center",
  "Scott Hall",
  "Douglass Student Center",
  "Cook Student Center",
].map((name, campus) => {
  const anchor = router.data.buildings.find(
    (b) => b.name === name && b.campus === campus,
  );
  assert.ok(anchor, "Missing landmark " + name);
  return { anchor };
});
let checked = 0,
  matched = 0;
for (const origin of landmarks)
  for (const target of landmarks) {
    if (origin === target) continue;
    const paths = connect(router, platforms, origin, target);
    for (const { start, end, service } of profiles) {
      const depart = journeys(service, paths, start, end).best;
      const arrive = journeys(service, paths, start, end, true).best;
      checked++;
      assert.equal(!!depart, !!arrive);
      if (!depart) continue;
      matched++;
      assert.ok(depart.arrive <= arrive.arrive && depart.leave <= arrive.leave);
      for (const plan of [depart, arrive]) {
        assert.ok(plan.leave >= start && plan.arrive <= end);
        const first = plan.before.walk;
        const last = plan.legs.length ? plan.after.walk : first;
        assert.ok(first && last);
        const a = first.alternateStart
          ? origin.anchor.alternate
          : origin.anchor;
        const b = last.alternateEnd ? target.anchor.alternate : target.anchor;
        assert.deepEqual(first.points[0], router.data.points[a.node]);
        assert.deepEqual(last.points.at(-1), router.data.points[b.node]);
      }
    }
  }
console.log({
  landmarkPairs: checked,
  feasiblePairs: matched,
  landmarkQueries: 2 * checked,
});
