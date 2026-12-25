import test from "node:test";
import assert from "node:assert/strict";
import bindings from "gtfs-realtime-bindings";
import trips from "../.gtfs/trips.json" with { type: "json" };
import { normalize } from "../core/vehicles.ts";
import { createReader } from "../server/vehicles.mjs";
const tripId = Object.keys(trips).find((id) => trips[id].route === "LX");
const vehicle = {
  vehicle: { id: "uuid", label: "123" },
  timestamp: 996,
  trip: { tripId },
  position: { latitude: 40.5, longitude: -74.45 },
};
function feed(rows, timestamp = 1000) {
  return bindings.transit_realtime.FeedMessage.encode({
    header: { gtfsRealtimeVersion: "2.0", timestamp },
    entity: rows.map((v, i) => ({
      id: String(i),
      vehicle: { ...vehicle, ...v },
    })),
  }).finish();
}
test("decodes local trips and keeps newest record per stable bus ID", () => {
  const { buses } = normalize(
    feed([{ timestamp: 998 }, { timestamp: 995 }]),
    1000,
  );
  assert.equal(buses.length, 1);
  assert.equal(buses[0].time, 998);
  assert.equal(buses[0].route, "LX");
  assert.equal(buses[0].id, "uuid");
  assert.equal(buses[0].label, "123");
  assert.ok(Math.abs(buses[0].point[0] + 74.45) < 0.00001);
});
test("unmatched, invalid, expired and missing records stay off the map", () => {
  assert.deepEqual(
    normalize(
      feed([
        { trip: { tripId: "unknown" } },
        { vehicle: {} },
        { timestamp: 910 },
        { timestamp: 1020 },
        { position: null },
        { position: { latitude: 40.74, longitude: -74.19 } },
      ]),
      1000,
    ).buses,
    [],
  );
  assert.throws(() => normalize(feed([], 909), 1000));
  assert.throws(() => normalize(new Uint8Array([255]), 1000));
});
test("concurrent callers share one snapshot or failure", async () => {
  let count = 0;
  const read = createReader(async () => {
    count++;
    return { timestamp: Date.now() / 1000, buses: [] };
  });
  await Promise.all([read(), read(), read()]);
  assert.equal(count, 1);
  const fail = createReader(async () => {
    count++;
    throw Error("offline");
  });
  await assert.rejects(fail);
  await assert.rejects(fail);
  assert.equal(count, 2);
});
test("conflicting labels in one feed retain the newest location without claiming a model", () => {
  const rows = [
    { timestamp: 995, vehicle: { id: "test", label: "4057" } },
    { timestamp: 996, vehicle: { id: "test" } },
    { timestamp: 997, vehicle: { id: "test", label: "4058" } },
  ];
  for (const order of [rows, [...rows].reverse()]) {
    const { buses } = normalize(feed(order), 1000);
    assert.equal(buses.length, 1);
    assert.equal(buses[0].time, 997);
    assert.equal(buses[0].label, "4058");
    assert.equal(buses[0].identity, "conflict");
  }
});
