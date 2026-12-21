import test from "node:test";
import assert from "node:assert/strict";
import bindings from "gtfs-realtime-bindings";
import trips from "../.gtfs/trips.json" with { type: "json" };
import { normalize } from "../core/arrivals.ts";
import { createReader } from "../server/arrivals.mjs";
const [tripId, second] = Object.keys(trips).filter(
  (t) => trips[t].route === "LX" && trips[t].pattern === 0,
);
const call = { stopId: "10071", arrival: { time: 1200 } };
const update = {
  trip: { tripId },
  vehicle: { id: "a", label: "123" },
  timestamp: 1000,
  stopTimeUpdate: [call],
};
function encode(rows, timestamp = 1000) {
  return bindings.transit_realtime.FeedMessage.encode({
    header: { gtfsRealtimeVersion: "2.0", timestamp },
    entity: rows.map((u) => ({
      id: "reused",
      tripUpdate: { ...update, ...u },
    })),
  }).finish();
}
test("terminal duplicates collapse but distinct buses and later visits remain", () => {
  const { arrivals } = normalize(
    encode([
      {},
      { trip: { tripId: second } },
      { vehicle: { id: "b" } },
      { stopTimeUpdate: [{ ...call, arrival: { time: 1030 } }] },
    ]),
    1000,
  );
  assert.deepEqual(
    arrivals.map((a) => [a.route, a.id, a.at]),
    [
      ["LX", "a", 1030],
      ["LX", "a", 1200],
      ["LX", "b", 1200],
    ],
  );
});
test("reject skipped, no-data, canceled, unmatched, expired, stale and delay-only records", () => {
  const calls = [
    { scheduleRelationship: 1 },
    { scheduleRelationship: 2 },
    { stopId: "10052" },
    { arrival: { time: 999 } },
    { arrival: { delay: 100 } },
    { arrival: null, departure: { time: 1300 } },
  ];
  assert.deepEqual(
    normalize(
      encode([
        { trip: { tripId, scheduleRelationship: 3 } },
        { trip: { tripId: "other" } },
        { timestamp: 910 },
        { stopTimeUpdate: calls.map((s) => ({ ...call, ...s })) },
      ]),
      1000,
    ).arrivals,
    [],
  );
  assert.throws(() => normalize(encode([{}], 909), 1000));
});
test("cache drops passed events and stale rows", async () => {
  const now = Date.now() / 1000;
  const read = createReader(async () => ({
    timestamp: now,
    arrivals: [
      { time: now, at: now - 10 },
      { time: now - 95, at: now + 60 },
      { time: now, at: now + 10 },
    ],
  }));
  assert.equal((await read()).arrivals.length, 1);
});

test("match a canceled run and a skipped call without hiding another occurrence", () => {
  const dated = { tripId, startDate: "20261218" };
  const board = normalize(
    encode([
      {
        trip: dated,
        stopTimeUpdate: [
          { ...call, stopSequence: 4 },
          { ...call, stopSequence: 4, scheduleRelationship: 1 },
          { ...call, arrival: { time: 1300 }, stopSequence: 7 },
        ],
      },
      { trip: { tripId: second, scheduleRelationship: 3 } },
      {
        trip: { tripId: second },
        stopTimeUpdate: [{ ...call, arrival: { time: 1350 } }],
      },
      { trip: { tripId: "unmapped", scheduleRelationship: 3 } },
      { trip: { tripId, scheduleRelationship: 3 }, timestamp: 901 },
    ]),
    1000,
  );
  assert.deepEqual(
    board.arrivals.map((a) => [a.at, a.sequence, a.serviceDate]),
    [[1300, 7, "20261218"]],
  );
  assert.deepEqual(
    board.notices.map((n) => [n.kind, n.stop, n.sequence, n.trip]),
    [
      ["skipped", call.stopId, 4, tripId],
      ["canceled", undefined, undefined, second],
    ],
  );
});
