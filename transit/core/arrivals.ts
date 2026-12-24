import index from "../.gtfs/trips.json" with { type: "json" };
import snapshot from "../app/gtfs.json" with { type: "json" };
import { decode, fresh, download, type ObserveFeed } from "./realtime.ts";

import type { Snapshot, Trip, Prediction, Disruption } from "./contracts.ts";
const trips: Record<string, Trip> = index;
const endpoint = "https://rutgers.tripshot.com/v1/gtfs/realtime/tripUpdate";
const patterns = new Map(
  snapshot.network.map((r) => [
    r.id,
    r.patterns.map((p) => new Set(p.ids.map((i) => snapshot.stops[i].id))),
  ]),
);
export function normalize(
  bytes: Uint8Array,
  now = Date.now() / 1000,
  observe?: ObserveFeed,
): Snapshot<"arrivals"> {
  const feed = decode(bytes, now);
  const { timestamp, entity } = feed;
  const events = new Map<string, Prediction>();
  const notices = new Map<string, Disruption>();
  function flag(n: Disruption) {
    const key = JSON.stringify([
      n.trip,
      n.serviceDate,
      n.kind === "skipped" ? n.stop : null,
      n.sequence,
    ]);
    if ((notices.get(key)?.time ?? -1) < n.time) notices.set(key, n);
  }
  for (const item of entity) {
    const u = item.tripUpdate;
    const trip = u?.trip?.tripId;
    // Only scheduled trips matched to the imported New Brunswick service.
    if (item.isDeleted || !trip || !Object.hasOwn(trips, trip) || !u?.trip)
      continue;
    const time = Object.hasOwn(u, "timestamp")
      ? Number(u.timestamp)
      : timestamp;
    if (!fresh(time, now)) continue;
    const { route, pattern } = trips[trip];
    const day = u.trip.startDate;
    if (day && !/^[0-9]{8}$/.test(day)) continue;
    const occurrence = {
      route,
      pattern,
      trip,
      time,
      ...(day ? { serviceDate: day } : {}),
    };
    if (u.trip.scheduleRelationship === 3) {
      flag({ ...occurrence, kind: "canceled" });
      continue;
    }
    if (u.trip.scheduleRelationship !== 0) continue;
    const stops = patterns.get(route)?.[pattern];
    const id = u.vehicle?.id || null,
      label = u.vehicle?.label || null;
    for (const s of u.stopTimeUpdate ?? []) {
      const stop = s.stopId,
        at = Number(s.arrival?.time);
      if (!stop || !stops?.has(stop)) continue;
      const seq = Object.hasOwn(s, "stopSequence")
        ? { sequence: Number(s.stopSequence) }
        : {};
      if (s.scheduleRelationship === 1) {
        flag({ ...occurrence, ...seq, kind: "skipped", stop });
        continue;
      }
      // No-data and delay-only events do not become ETAs.
      if (
        s.scheduleRelationship !== 0 ||
        !Number.isSafeInteger(at) ||
        at <= now
      )
        continue;
      // A terminal can appear on both sides of a trip boundary. The outer entity ID is reused.
      const key = JSON.stringify([route, stop, id || label || trip, at]);
      if (events.has(key) && events.get(key)!.time >= time) continue;
      events.set(key, { ...occurrence, ...seq, stop, at, id, label });
    }
  }
  // In a contradictory full snapshot, never advertise an explicitly
  // canceled trip or skipped call. Repeated terminal visits can be distinct.
  const byTrip = new Map<string, Disruption[]>();
  for (const n of notices.values()) {
    if (!byTrip.has(n.trip)) byTrip.set(n.trip, []);
    byTrip.get(n.trip)!.push(n);
  }
  const excluded = (p: Prediction) =>
    byTrip
      .get(p.trip)
      ?.some(
        (n) =>
          n.trip === p.trip &&
          (!n.serviceDate ||
            !p.serviceDate ||
            p.serviceDate === n.serviceDate) &&
          (n.kind === "canceled" ||
            (p.stop === n.stop &&
              (n.sequence == null ||
                p.sequence == null ||
                n.sequence === p.sequence))),
      );
  observe?.(feed, now);
  return {
    timestamp,
    ...(notices.size ? { notices: [...notices.values()] } : {}),
    arrivals: [...events.values()]
      .filter((p) => !notices.size || !excluded(p))
      .sort((a, b) => a.at - b.at),
  };
}
export function load(signal?: AbortSignal, observe?: ObserveFeed) {
  return download(
    endpoint,
    (bytes) => normalize(bytes, Date.now() / 1000, observe),
    signal,
  );
}
