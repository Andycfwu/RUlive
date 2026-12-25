import { decode, fresh, download, type ObserveFeed } from "./realtime.ts";
import index from "../.gtfs/trips.json" with { type: "json" };

import type { Snapshot, Trip, Vehicle } from "./contracts.ts";
const trips: Record<string, Trip> = index;
const endpoint =
  "https://rutgers.tripshot.com/v1/gtfs/realtime/vehiclePosition";
export function normalize(
  bytes: Uint8Array,
  now = Date.now() / 1000,
  observe?: ObserveFeed,
): Snapshot<"buses"> {
  const feed = decode(bytes, now);
  const { timestamp, entity } = feed;
  const buses = new Map<string, Vehicle>();
  const labels = new Map<string, string>();
  for (const item of entity) {
    const v = item.vehicle;
    const id = v?.vehicle?.id;
    const trip = v?.trip?.tripId;
    if (
      item.isDeleted ||
      !id ||
      !trip ||
      !Object.hasOwn(trips, trip) ||
      !v?.position
    )
      continue;
    const { latitude: lat, longitude: lon } = v.position;
    const time = Number(v.timestamp);
    if (
      !fresh(time, now) ||
      !(lat > 40.4 && lat < 40.6 && lon > -74.6 && lon < -74.35)
    )
      continue;
    const previous = buses.get(id);
    const label = v.vehicle?.label || null;
    // A tracker can appear in several entities. Keep the newest coordinate
    // even if labels disagree, but never trust its exterior assignment.
    if (label && !labels.has(id)) labels.set(id, label);
    if (previous && label && labels.get(id) !== label)
      previous.identity = "conflict";
    if (previous && previous.time >= time) continue;
    buses.set(id, {
      id,
      label,
      ...(previous?.identity ? { identity: previous.identity } : {}),
      ...trips[trip],
      point: [lon, lat],
      time,
    });
  }
  observe?.(feed, now);
  return { timestamp, buses: [...buses.values()] };
}
export function load(signal?: AbortSignal, observe?: ObserveFeed) {
  return download(
    endpoint,
    (bytes) => normalize(bytes, Date.now() / 1000, observe),
    signal,
  );
}
