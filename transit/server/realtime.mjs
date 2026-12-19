import bindings from "gtfs-realtime-bindings";
export const fresh = (t, now) => t > now - 90 && t <= now + 15;
export function decode(bytes, now) {
  const { header, entity } =
    bindings.transit_realtime.FeedMessage.decode(bytes);
  const timestamp = Number(header.timestamp);
  if (header.incrementality !== 0 || !fresh(timestamp, now))
    throw new Error("Missing or stale full snapshot");
  return { timestamp, entity };
}
export async function download(endpoint, normalize) {
  const res = await fetch(endpoint, {
    cache: "no-store",
    signal: AbortSignal.timeout(6500),
    redirect: "error",
  });
  if (!res.ok) throw new Error("TripShot HTTP " + res.status);
  return normalize(new Uint8Array(await res.arrayBuffer()));
}
// One shared request per process, only while a viewer asks. Cache failures too.
export function sharedReader(load, key) {
  let pending,
    next = 0;
  return async () => {
    if (!pending || Date.now() >= next) {
      next = Date.now() + 15000;
      pending = load().catch((error) => {
        next = Date.now() + 30000;
        throw error;
      });
    }
    const result = await pending;
    const now = Date.now() / 1000;
    if (!fresh(result.timestamp, now)) throw new Error("Expired snapshot");
    return {
      ...result,
      now,
      [key]: result[key].filter(
        (v) => fresh(v.time, now) && (key !== "arrivals" || v.at > now),
      ),
    };
  };
}
