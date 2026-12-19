import trips from "../.gtfs/trips.json" with { type: "json" };
import snapshot from "../app/gtfs.json" with { type: "json" };
import { decode, fresh, download, sharedReader } from "./realtime.mjs";

const endpoint = "https://rutgers.tripshot.com/v1/gtfs/realtime/tripUpdate";
const patterns = new Map(
  snapshot.network.map((r) => [
    r.id,
    r.patterns.map((p) => new Set(p.ids.map((i) => snapshot.stops[i].id))),
  ]),
);
export function normalize(bytes, now = Date.now() / 1000) {
  const { timestamp, entity } = decode(bytes, now);
  const events = new Map();
  for (const item of entity) {
    const u = item.tripUpdate;
    const trip = u?.trip?.tripId;
    // Only scheduled trips matched to the imported New Brunswick service.
    if (
      item.isDeleted ||
      !trip ||
      !Object.hasOwn(trips, trip) ||
      u.trip.scheduleRelationship !== 0
    )
      continue;
    const time = Object.hasOwn(u, "timestamp")
      ? Number(u.timestamp)
      : timestamp;
    if (!fresh(time, now)) continue;
    const { route, pattern } = trips[trip];
    const stops = patterns.get(route)?.[pattern];
    const id = u.vehicle?.id || null,
      label = u.vehicle?.label || null;
    for (const s of u.stopTimeUpdate) {
      const stop = s.stopId,
        at = Number(s.arrival?.time);
      // Ignore skipped/no-data calls and delay-only events. No timetable fallback.
      if (
        s.scheduleRelationship !== 0 ||
        !stops?.has(stop) ||
        !Number.isSafeInteger(at) ||
        at <= now
      )
        continue;
      // A terminal can appear on both sides of a trip boundary. The outer entity ID is reused.
      const key = JSON.stringify([route, stop, id || label || trip, at]);
      if (events.has(key) && events.get(key).time >= time) continue;
      events.set(key, { route, pattern, stop, at, time, id, label, trip });
    }
  }
  return {
    timestamp,
    arrivals: [...events.values()].sort((a, b) => a.at - b.at),
  };
}
export function createReader(load = () => download(endpoint, normalize)) {
  return sharedReader(load, "arrivals");
}
