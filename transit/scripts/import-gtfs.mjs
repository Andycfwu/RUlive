import { encode, decode } from "@googlemaps/polyline-codec/dist/index.esm.js";
import { mkdirSync } from "node:fs";
// Explicit, offline import. Never request or publish the source archive from a browser build.
import { readFileSync, writeFileSync, renameSync, statSync } from "node:fs";
import { createHash } from "node:crypto";
import assert from "node:assert/strict";
import { parse } from "csv-parse/sync";
import { unzipSync } from "fflate";
import { seasonal } from "../core/season.ts";

const input = process.argv[2] || ".gtfs/source.zip";
const source = readFileSync(input);
const files = [
  "agency",
  "routes",
  "trips",
  "stop_times",
  "stops",
  "calendar",
  "calendar_dates",
  "shapes",
  "feed_info",
];
let bytes = 0;
const archive = unzipSync(source, {
  filter: (entry) => {
    if (!files.some((name) => entry.name === name + ".txt")) return false;
    bytes += entry.originalSize;
    assert(bytes < 128 * 1024 * 1024, "GTFS exceeds import limit");
    return true;
  },
});
function table(name) {
  const content = archive[name + ".txt"];
  assert(content?.length, "Missing " + name);
  return parse(content, { columns: true, bom: true, skip_empty_lines: true });
}
const unique = (rows, key) => {
  const index = new Map(rows.map((row) => [row[key], row]));
  assert(
    index.size === rows.length && !index.has("") && !index.has(undefined),
    "Invalid " + key,
  );
  return index;
};
function add(index, key, value) {
  if (!index.has(key)) index.set(key, []);
  index.get(key).push(value);
}
function ordered(rows, key) {
  assert(rows?.length >= 2, "Missing or short " + key);
  rows.sort((a, b) => Number(a[key]) - Number(b[key]));
  assert(
    rows.every(
      (r, i) =>
        /^\d+$/.test(r[key]) &&
        (!i || Number(r[key]) > Number(rows[i - 1][key])),
    ),
    "Bad " + key,
  );
  return rows;
}
function point(lon, lat) {
  const p = [Number(lon), Number(lat)];
  assert(
    p[0] > -74.6 && p[0] < -74.35 && p[1] > 40.4 && p[1] < 40.6,
    "Outside New Brunswick service area: " + p,
  );
  return p;
}
function seconds(time) {
  assert(/^\d{1,2}:[0-5]\d:[0-5]\d$/.test(time), "Bad time " + time);
  const [h, m, s] = time.split(":").map(Number);
  return h * 3600 + m * 60 + s;
}
assert.equal(table("agency")[0].agency_timezone, "America/New_York");
const feed = table("feed_info")[0];
assert.equal(feed.feed_publisher_name, "TripShot");
// Campus and display order are RuLive metadata. Fail closed on changed stop IDs.
const groups = [
  ["10071", "10029", "10065", "153546"],
  [
    "10052",
    "10039",
    "10034",
    "21050",
    "10041",
    "10089",
    "10060",
    "188704",
    "08abc1a6-4745-4484-a4c5-825fb876884e",
  ],
  [
    "10035",
    "27767",
    "10038",
    "12913",
    "10075",
    "62662",
    "48ce8d17-f612-45a7-a239-195cb23fd3c0",
  ],
  ["10036", "10037", "10061", "10026"],
  ["10059", "10042"],
  ["7a9c809b-f578-4fa3-956f-d3b7f5ec8c3c"],
];
const scope = [
  "LX",
  "B",
  "BL",
  "REXL",
  "A",
  "C",
  "EE",
  "F",
  "H",
  "REXB",
  "WKND1",
  "WKND2",
  "All Campus",
  "HLX",
  "Knightsbridge",
];
const allRoutes = unique(table("routes"), "route_short_name");
// Break services have their own trip IDs, shapes and calendar exceptions.
// Keep the base network mandatory and the numbered seasonal loops optional.
for (const name of allRoutes.keys()) {
  if (seasonal(name)) scope.push(name);
}
const selected = scope.map((name) => {
  const r = allRoutes.get(name);
  assert(r, "Missing route " + name);
  return r;
});
const byRoute = unique(selected, "route_id");
const trips = unique(
  table("trips").filter((t) => byRoute.has(t.route_id)),
  "trip_id",
);
const calls = new Map(),
  shapes = new Map(),
  routeTrips = new Map();
for (const row of table("stop_times"))
  if (trips.has(row.trip_id)) add(calls, row.trip_id, row);
const shapeIds = new Set();
for (const trip of trips.values()) {
  shapeIds.add(trip.shape_id);
  add(routeTrips, trip.route_id, trip);
}
for (const row of table("shapes"))
  if (shapeIds.has(row.shape_id)) add(shapes, row.shape_id, row);
const allStops = unique(table("stops"), "stop_id");
const used = new Set([...calls.values()].flat().map((c) => c.stop_id));
const stops = groups.flatMap((ids, campus) =>
  ids
    .filter((id) => used.has(id))
    .map((id) => {
      const row = allStops.get(id);
      assert(row?.stop_name, "Missing stop " + id);
      return {
        id,
        campus,
        name: row.stop_name,
        point: point(row.stop_lon, row.stop_lat),
      };
    }),
);
assert.deepEqual(
  new Set(stops.map((s) => s.id)),
  used,
  "Review unmapped TripShot stops",
);
assert(stops[0].id === "10071" && stops[0].name === "Livingston Plaza");
const stopIndex = new Map(stops.map((s, i) => [s.id, i]));
const pathIndex = new Map(),
  paths = [],
  shapeMap = new Map();
for (const id of shapeIds) {
  const points = ordered(shapes.get(id), "shape_pt_sequence").map((p) =>
    point(p.shape_pt_lon, p.shape_pt_lat),
  );
  const key = JSON.stringify(points);
  if (!pathIndex.has(key)) pathIndex.set(key, paths.push(points) - 1);
  shapeMap.set(id, pathIndex.get(key));
}
const service = unique(table("calendar"), "service_id");
const exceptions = new Map();
for (const e of table("calendar_dates")) {
  assert(["1", "2"].includes(e.exception_type));
  if (!exceptions.has(e.service_id)) exceptions.set(e.service_id, new Map());
  exceptions.get(e.service_id).set(e.date, e.exception_type === "1");
}
const weekdays = [
  "sunday",
  "monday",
  "tuesday",
  "wednesday",
  "thursday",
  "friday",
  "saturday",
];
const dates = new Map();
for (const [id, c] of service) {
  const days = new Set();
  const start = Date.parse(
    c.start_date.replace(/^(....)(..)(..)$/, "$1-$2-$3"),
  );
  assert(Number.isFinite(start));
  for (let t = start; ; t += 86400000) {
    const d = new Date(t),
      key = d.toISOString().slice(0, 10).replaceAll("-", "");
    if (key > c.end_date) break;
    assert(t - start <= 86400000 * 1500);
    if (c[weekdays[d.getUTCDay()]] === "1") days.add(key);
  }
  for (const [date, active] of exceptions.get(id) || [])
    active ? days.add(date) : days.delete(date);
  dates.set(id, days);
}
// Services may also be defined entirely by additions in calendar_dates.
for (const [id, changes] of exceptions)
  if (!dates.has(id))
    dates.set(
      id,
      new Set(
        [...changes].filter(([, active]) => active).map(([date]) => date),
      ),
    );
// Index by Eastern service date, represented as a UTC day number to
// avoid DST gaps. Repeated service windows share a single pair of times.
function calendar(spans) {
  const days = Object.keys(spans).map(
    (d) => Date.parse(d.replace(/^(....)(..)(..)$/, "$1-$2-$3")) / 86400000,
  );
  const start = Math.min(...days),
    end = Math.max(...days);
  assert(
    Number.isInteger(start) && Number.isInteger(end) && end - start <= 1500,
  );
  const slots = Array(end - start + 1).fill(-1),
    windows = [];
  for (const [i, pair] of Object.values(spans).entries()) {
    let id = windows.findIndex(([a, b]) => a === pair[0] && b === pair[1]);
    if (id < 0) id = windows.push(pair) - 1;
    slots[days[i] - start] = id;
  }
  return { start, slots, windows };
}
const tripIndex = new Map();
const network = selected.map((r) => {
  const variants = new Map(),
    spans = {};
  for (const t of routeTrips.get(r.route_id) || []) {
    const seq = ordered(calls.get(t.trip_id), "stop_sequence");
    const ids = seq.map((c) => stopIndex.get(c.stop_id));
    const path = shapeMap.get(t.shape_id);
    const key = [path, ...ids].join(",");
    if (!variants.has(key)) variants.set(key, { path, ids, count: 0 });
    variants.get(key).count++;
    tripIndex.set(t.trip_id, {
      route: r.route_short_name,
      variant: variants.get(key),
    });
    const start = seconds(seq[0].departure_time),
      end = seconds(seq.at(-1).arrival_time);
    assert(end >= start && end < 172800, "Invalid service interval");
    assert(dates.has(t.service_id), "Unknown service " + t.service_id);
    for (const day of dates.get(t.service_id)) {
      const old = spans[day] || [start, end];
      spans[day] = [Math.min(start, old[0]), Math.max(end, old[1])];
    }
  }
  const patterns = [...variants.values()].sort(
    (a, b) => b.count - a.count || a.path - b.path,
  );
  assert(
    patterns.length && Object.keys(spans).length,
    "No trips for " + r.route_short_name,
  );
  assert.deepEqual(
    new Set(patterns[0].ids),
    new Set(patterns.flatMap((p) => p.ids)),
    "Review branches for " + r.route_short_name,
  );
  for (const t of routeTrips.get(r.route_id)) {
    const entry = tripIndex.get(t.trip_id);
    tripIndex.set(t.trip_id, {
      route: entry.route,
      pattern: patterns.indexOf(entry.variant),
    });
  }
  return {
    id: r.route_short_name,
    gtfsId: r.route_id,
    name: r.route_long_name,
    patterns,
    calendar: calendar(spans),
  };
});
const snapshot = {
  source: "https://rutgers.tripshot.com/v1/gtfs.zip",
  publisher: feed.feed_publisher_name,
  version: feed.feed_version,
  sha256: createHash("sha256").update(source).digest("hex"),
  retrieved:
    input === "/schedule/candidate.zip"
      ? new Date(process.env.GTFS_RETRIEVED).toISOString()
      : statSync(input).mtime.toISOString(),
  trips: trips.size,
  shapes: shapes.size,
  stops,
  network,
};
const geometry = paths.map((points) => {
  const encoded = encode(
    points.map(([lon, lat]) => [lat, lon]),
    5,
  );
  assert.deepEqual(
    decode(encoded, 5).map(([lat, lon]) => [lon, lat]),
    points,
    "Review increased TripShot coordinate precision",
  );
  return encoded;
});
// The browser requests this independently when planning a trip. The day
// numbers are Eastern calendar labels. GTFS seconds can extend past midnight.
const serviceIndex = new Map();
const days = [];
const runs = [];
const byName = new Map(network.map((r, i) => [r.id, i]));
for (const { trip_id, service_id } of trips.values()) {
  if (!serviceIndex.has(service_id)) {
    const labels = [...dates.get(service_id)]
      .sort()
      .map(
        (label) =>
          Date.parse(label.replace(/^(....)(..)(..)$/, "$1-$2-$3")) / 86400000,
      );
    assert(labels.every(Number.isInteger), "Invalid service date");
    serviceIndex.set(service_id, days.push(labels) - 1);
  }
  const { route, pattern } = tripIndex.get(trip_id);
  const times = [];
  let last = 0;
  for (const c of calls.get(trip_id)) {
    const arrive = seconds(c.arrival_time),
      leave = seconds(c.departure_time);
    assert(
      last <= arrive && arrive <= leave && leave < 48 * 3600,
      "Review stop times",
    );
    last = leave;
    // By-arrangement or unsupported pickup and drop-off are never assumed.
    const allowed = (field) => !field || field === "0";
    const flags =
      Number(allowed(c.pickup_type)) | (Number(allowed(c.drop_off_type)) << 1);
    times.push(Number(c.stop_sequence), arrive, leave, flags);
  }
  runs.push([
    trip_id,
    byName.get(route),
    pattern,
    serviceIndex.get(service_id),
    times,
  ]);
}
const timetable = { schema: 1, version: snapshot.sha256, days, runs };
mkdirSync("public", { recursive: true });
const scheduleFile = "public/timetable-v1.json";
writeFileSync(scheduleFile + ".tmp", JSON.stringify(timetable));
renameSync(scheduleFile + ".tmp", scheduleFile);

writeFileSync("app/geometry.json.tmp", JSON.stringify(geometry));
renameSync("app/geometry.json.tmp", "app/geometry.json");
mkdirSync(".gtfs", { recursive: true });
const indexFile = ".gtfs/trips.json";
writeFileSync(
  indexFile + ".tmp",
  JSON.stringify(Object.fromEntries(tripIndex)),
);
renameSync(indexFile + ".tmp", indexFile);
const dest = "app/gtfs.json";
writeFileSync(dest + ".tmp", JSON.stringify(snapshot));
renameSync(dest + ".tmp", dest);
console.log(
  "Imported",
  network.length,
  "routes,",
  stops.length,
  "stops,",
  trips.size,
  "trips,",
  shapes.size,
  "shape IDs and",
  paths.length,
  "distinct paths",
);
