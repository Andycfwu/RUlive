import { limitedBytes } from "./limited.ts";
import bindings from "gtfs-realtime-bindings";
import type { Snapshot, Feeds } from "./contracts.ts";
export const refreshMs = 15000,
  retryMs = 30000;
export const maxAgeSeconds = 90;
export const fresh = (t: number, now: number) =>
  t > now - maxAgeSeconds && t <= now + 15;
export function decode(bytes: Uint8Array, now: number) {
  const { header, entity } =
    bindings.transit_realtime.FeedMessage.decode(bytes);
  const timestamp = Number(header.timestamp);
  if (header.incrementality !== 0 || !fresh(timestamp, now))
    throw new Error("Missing or stale full snapshot");
  return { timestamp, entity };
}
export type ObserveFeed = (
  feed: ReturnType<typeof decode>,
  now: number,
) => void;
export async function download<T>(
  endpoint: string,
  normalize: (bytes: Uint8Array) => T,
  signal?: AbortSignal,
) {
  const res = await fetch(endpoint, {
    cache: "no-store",
    signal: signal
      ? AbortSignal.any([signal, AbortSignal.timeout(6500)])
      : AbortSignal.timeout(6500),
    redirect: "error",
  });
  if (!res.ok) {
    await res.body?.cancel();
    throw new Error("TripShot HTTP " + res.status);
  }
  return normalize(await limitedBytes(res, 8 * 1024 * 1024));
}

// Recheck age on every read, even while the upstream service is offline.
export function current<K extends keyof Feeds>(
  key: K,
  result: Snapshot<K>,
  now = Date.now() / 1000,
) {
  if (!fresh(result.timestamp, now)) throw new Error("Expired snapshot");
  return {
    ...result,
    ...(result.notices
      ? { notices: result.notices.filter((n) => fresh(n.time, now)) }
      : {}),
    now,
    [key]: result[key].filter(
      (v) => fresh(v.time, now) && (!("at" in v) || v.at > now),
    ),
  };
}
