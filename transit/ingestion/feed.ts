import type { Feeds, Snapshot, ResponseData } from "../core/contracts.ts";
import { current, fresh, refreshMs, retryMs } from "../core/realtime.ts";
import { setTimeout as sleep } from "node:timers/promises";
import type { Monitor } from "../core/monitor.ts";

// Keep health and logs free of payloads, request URLs and credentials.
function failure(cause: unknown) {
  if (!(cause instanceof Error)) return "upstream";
  if (cause.name === "TimeoutError") return "timeout";
  if (/^TripShot HTTP \d{3}$/.test(cause.message)) return cause.message;
  if (
    cause.message === "Missing or stale full snapshot" ||
    cause.message === "Expired snapshot"
  )
    return "stale";
  if (cause.message === "Regressing feed timestamp") return "regressed";
  return "upstream";
}

export function createFeed<K extends keyof Feeds>(
  key: K,
  load: (signal: AbortSignal) => Promise<Snapshot<K>>,
  clock = Date.now,
  share?: (feed: K, snapshot: Snapshot<K>) => Promise<boolean>,
  monitor?: Monitor,
) {
  let latest: Snapshot<K> | undefined;
  let lastSuccess: number | null = null;
  let failures = 0;
  let error: string | null = null;
  let next = 0;
  let busy = false;
  let redis = share ? "pending" : "disabled";
  let retryWrite = Infinity;

  async function publish() {
    retryWrite = Infinity;
    if (!share || !latest || !fresh(latest.timestamp, clock() / 1000)) return;
    const finish = monitor?.start("redis_write", key);
    try {
      redis = (await share(key, latest)) ? "published" : "already-current";
      finish?.(true);
    } catch {
      redis = "unavailable";
      finish?.(false);
      // Only retry the most recent snapshot, keeping its absolute expiry.
      retryWrite = clock() + 5000;
    }
  }
  async function poll(signal: AbortSignal) {
    if (signal.aborted || busy) return;
    busy = true;
    try {
      const started = clock();
      if (started >= next) {
        const finish = monitor?.start("tripshot", key);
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
          finish?.(true);
          retryWrite = clock();
        } catch (cause) {
          if (signal.aborted) return;
          failures++;
          error = failure(cause);
          finish?.(false, error);
          next = clock() + retryMs * 2 ** Math.min(failures - 1, 2);
        }
      }
      if (!signal.aborted && clock() >= retryWrite) await publish();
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
      nextPollAt: next ? next / 1000 : null,
      nextWriteRetryAt: Number.isFinite(retryWrite) ? retryWrite / 1000 : null,
    };
  }
  async function run(signal: AbortSignal) {
    while (!signal.aborted) {
      await poll(signal);
      if (signal.aborted) return;
      try {
        await sleep(
          Math.max(0, Math.min(next, retryWrite) - clock()),
          undefined,
          { signal },
        );
      } catch (e) {
        if (!signal.aborted) throw e;
      }
    }
  }
  return { poll, read, health, run };
}
