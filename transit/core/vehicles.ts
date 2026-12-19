import { decode, fresh, download } from "./realtime.ts";
import index from "../.gtfs/trips.json" with { type: "json" };

import type { Snapshot, Trip, Vehicle } from "./contracts.ts";
const trips: Record<string, Trip> = index;
const endpoint =
  "https://rutgers.tripshot.com/v1/gtfs/realtime/vehiclePosition";
export function normalize(
  bytes: Uint8Array,
  now = Date.now() / 1000,
): Snapshot<"buses"> {
  const { timestamp, entity } = decode(bytes, now);
  const buses = new Map<string, Vehicle>();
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
    if (buses.has(id) && buses.get(id)!.time >= time) continue;
    buses.set(id, {
      id,
      label: v.vehicle?.label || null,
      ...trips[trip],
      point: [lon, lat],
      time,
    });
  }
  return { timestamp, buses: [...buses.values()] };
}
export function load(signal?: AbortSignal) {
  return download(endpoint, normalize, signal);
}
