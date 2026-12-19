import type { Feeds, Snapshot, ResponseData } from "../core/contracts.ts";
import { current, fresh, refreshMs, retryMs } from "../core/realtime.ts";
import { setTimeout as sleep } from "node:timers/promises";

// One owner per feed. A slow or unavailable feed never blocks its sibling.
export function createFeed<K extends keyof Feeds>(
  key: K,
  load: (signal: AbortSignal) => Promise<Snapshot<K>>,
  clock = Date.now,
  share?: (feed: K, snapshot: Snapshot<K>) => Promise<boolean>,
) {
  let latest: Snapshot<K> | undefined;
  let lastSuccess: number | null = null;
  let failures = 0;
  let error: string | null = null;
  let next = 0;
  let busy = false;
  let redis = share ? "pending" : "disabled";

  async function poll(signal: AbortSignal) {
    if (signal.aborted || busy || clock() < next) return;
    busy = true;
    const started = clock();
    try {
      const incoming = await load(signal);
      if (signal.aborted) return;
      const now = clock() / 1000;
      if (!fresh(incoming.timestamp, now)) throw Error("Expired snapshot");
      if (
        latest &&
        fresh(latest.timestamp, now) &&
        incoming.timestamp < latest.timestamp
      )
        throw Error("Regressing feed timestamp");
      latest = incoming;
      lastSuccess = now;
      failures = 0;
      error = null;
      next = started + refreshMs;
      // A cache outage must not discard accepted data or back off TripShot.
      if (share) {
        redis = "pending";
        try {
          redis = (await share(key, incoming))
            ? "published"
            : "already-current";
        } catch {
          redis = "unavailable";
        }
      }
    } catch (cause) {
      if (signal.aborted) return;
      failures++;
      error = cause instanceof Error ? cause.message : "Upstream error";
      next = clock() + retryMs;
    } finally {
      busy = false;
    }
  }
  function read(): ResponseData<K> | null {
    const now = clock() / 1000;
    if (!latest || !fresh(latest.timestamp, now)) return null;
    return current(key, latest, now);
  }
  function health() {
    const data = read();
    return {
      status: data
        ? failures
          ? "degraded"
          : "ok"
        : failures || latest
          ? "unavailable"
          : "starting",
      redis,
      timestamp: latest?.timestamp ?? null,
      lastSuccess,
      failures,
      error,
      count: data ? data[key].length : null,
    };
  }
  async function run(signal: AbortSignal) {
    while (!signal.aborted) {
      await poll(signal);
      if (signal.aborted) return;
      try {
        await sleep(Math.max(0, next - clock()), undefined, { signal });
      } catch (e) {
        if (!signal.aborted) throw e;
      }
    }
  }
  return { poll, read, health, run };
}
