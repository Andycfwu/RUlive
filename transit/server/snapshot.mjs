import network from "../app/gtfs.json" with { type: "json" };
import { current } from "../core/realtime.ts";

// Coalesce simultaneous fallback requests. Never mix static schedule versions.
let pending;
async function snapshot() {
  const response = await fetch("http://127.0.0.1:4191/v1/snapshot", {
    cache: "no-store",
    redirect: "error",
    signal: AbortSignal.timeout(1200),
  });
  if (!response.ok) {
    await response.body?.cancel();
    return null;
  }
  const data = await response.json();
  return data.version === network.sha256 ? data : null;
}
export async function readFeed(key, legacy) {
  pending ??= snapshot()
    .catch(() => null)
    .finally(() => {
      pending = undefined;
    });
  const data = (await pending)?.[key];
  if (data) {
    try {
      return { ...current(key, data), version: network.sha256 };
    } catch {
      /* Stale shared state. Use the on-demand reader. */
    }
  }
  if (process.env.TRANSIT_SHARED_ONLY === "1" || network.sha256 === "synthetic")
    throw Error("Shared service unavailable");
  return legacy();
}
