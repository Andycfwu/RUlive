import assert from "node:assert/strict";
import { test } from "node:test";
import { mkdtempSync, mkdirSync, rmSync } from "node:fs";
import { join } from "node:path";
import { tmpdir } from "node:os";
import bindings from "gtfs-realtime-bindings";
import { createFleet, readFleet } from "../ingestion/fleet.ts";
import { createFeed } from "../ingestion/feed.ts";
import { load as gps, normalize } from "../core/vehicles.ts";
import { load as eta } from "../core/arrivals.ts";
import trips from "../.gtfs/trips.json" with { type: "json" };

function file(t) {
  const dir = mkdtempSync(join(tmpdir(), "rulive-fleet-"));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  return join(dir, "test.sqlite");
}
const id = "12345678-abcd-4000-a000-123456789012";
const vehicle = { id, label: "4054E" };
const tripId =
  Object.keys(trips).find((k) => trips[k].route === "Winter 1") ??
  Object.keys(trips).find((k) => trips[k].route === "LX");
const position = { latitude: 40.52, longitude: -74.44 };
function encode(timestamp, entity) {
  return bindings.transit_realtime.FeedMessage.encode({
    header: { timestamp, gtfsRealtimeVersion: "2.0" },
    entity: entity.map((row, i) => ({ id: String(i), ...row })),
  }).finish();
}
test("one GPS and one ETA fetch per interval also populate a restart-safe private registry", async (t) => {
  const path = file(t);
  const fleet = createFleet(path);
  t.after(fleet.close);
  let now = 1000;
  const requests = [];
  t.mock.method(Date, "now", () => now * 1000);
  t.mock.method(globalThis, "fetch", async (url) => {
    requests.push(url.split("/").at(-1));
    const row = { timestamp: now, vehicle, trip: { tripId } };
    return new Response(
      encode(
        now,
        url.endsWith("/vehiclePosition")
          ? [
              { vehicle: { ...row, position } },
              {
                vehicle: {
                  ...row,
                  trip: { tripId: "other" },
                  vehicle: { id: id.replace(/^1/, "2"), label: "2508" },
                  position,
                },
              },
            ]
          : [
              {
                tripUpdate: {
                  ...row,
                  stopTimeUpdate: [
                    { stopId: "10071", arrival: { time: now + 120 } },
                  ],
                },
              },
            ],
      ),
    );
  });
  const a = createFeed("buses", (s) => gps(s, fleet.observe));
  const b = createFeed("arrivals", (s) => eta(s, fleet.observe));
  for (now of [1000, 1001, 1014, 1015]) {
    const signal = new AbortController().signal;
    await Promise.all([a.poll(signal), b.poll(signal)]);
  }
  assert.deepEqual(requests, [
    "vehiclePosition",
    "tripUpdate",
    "vehiclePosition",
    "tripUpdate",
  ]);
  assert.equal(a.read().buses.length, 1);
  assert.equal(a.read().buses[0].route, trips[tripId].route);
  assert.equal(b.read().arrivals[0].route, trips[tripId].route);
  fleet.close();
  const rows = readFleet(path);
  assert.equal(rows.length, 2);
  assert.deepEqual(
    { ...rows[1] },
    {
      id,
      label: "4054E",
      first_seen: 1000,
      gps: 1015,
      eta: 1015,
      needs_review: 0,
    },
  );
  const reopened = createFleet(path);
  t.after(reopened.close);
  normalize(
    encode(1020, [
      { vehicle: { vehicle: { id, label: "2309" }, timestamp: 1020 } },
      {
        vehicle: {
          vehicle: { id: id.replace(/^1/, "3"), label: "4054E" },
          timestamp: 1020,
        },
      },
    ]),
    1020,
    reopened.observe,
  );
  assert.equal(readFleet(path).filter((r) => r.needs_review).length, 3);
});
test("stale, deleted, canceled and malformed identities are excluded and storage recovers independently", (t) => {
  const dir = file(t);
  const path = join(dir, "registry");
  const fleet = createFleet(path);
  t.after(fleet.close);
  const row = { timestamp: 1000, trip: { tripId }, vehicle, position };
  const bytes = encode(1000, [
    { vehicle: row },
    { vehicle: { ...row, timestamp: 900, vehicle: { id, label: "12491" } } },
    { isDeleted: true, vehicle: { ...row, vehicle: { id, label: "2741" } } },
    {
      tripUpdate: {
        ...row,
        trip: { tripId, scheduleRelationship: 3 },
        vehicle: { id, label: "2742" },
      },
    },
    { vehicle: { ...row, vehicle: { id, label: "invalid" } } },
    { vehicle: { ...row, vehicle: { id: "bad", label: "2743" } } },
  ]);
  assert.equal(normalize(bytes, 1000, fleet.observe).buses.length, 2);
  assert.equal(fleet.status(), "unavailable");
  mkdirSync(dir);
  normalize(bytes, 1000, fleet.observe);
  assert.equal(fleet.status(), "ok");
  assert.equal(readFleet(path).length, 1);
  assert.throws(() => normalize(bytes, 1200, fleet.observe), /stale/);
});
