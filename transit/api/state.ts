import { createClient } from "@redis/client";
import type { Feeds, ResponseData } from "../core/contracts.ts";
import { current, fresh, maxAgeSeconds } from "../core/realtime.ts";
import { createStore } from "../ingestion/redis.ts";
import type { Monitor } from "../core/monitor.ts";

type Feed = keyof Feeds;
const names = ["buses", "arrivals"] as const;

// One read per notification across all viewers. Serialize reads per feed and
// remember a notification arriving while a previous read is still in flight.
export function createState(
  url: string,
  version: string,
  notify: (name: Feed, data: unknown) => void,
  monitor: Monitor,
) {
  const store = createStore(url, version);
  let stopped = false;
  function channel<K extends Feed>(name: K) {
    let data: ResponseData<K> | null = null;
    let expiry: NodeJS.Timeout | undefined;
    let pending: Promise<void> | undefined;
    let dirty = false;
    let readable = false;
    function read(now: number) {
      return data && fresh(data.timestamp, now)
        ? current(name, data, now)
        : null;
    }
    function replace(next: ResponseData<K> | null) {
      if (data?.timestamp === next?.timestamp) return;
      clearTimeout(expiry);
      data = next;
      monitor.transition("feed", name, data !== null);
      if (data) {
        const deadline = (data.timestamp + maxAgeSeconds) * 1000;
        expiry = setTimeout(
          () => replace(null),
          Math.max(0, deadline - Date.now()),
        );
      }
      notify(name, data);
    }
    async function drain() {
      while (dirty && !stopped) {
        dirty = false;
        const finish = monitor.start("redis_read", name);
        try {
          const value = await store.read(name);
          if (stopped) return;
          readable = true;
          finish(true);
          replace(value);
        } catch {
          // A Redis failure is not a valid empty feed.
          readable = false;
          if (!stopped) finish(false);
          if (!stopped) replace(null);
        }
      }
    }
    function refresh() {
      dirty = true;
      if (!pending)
        pending = drain().finally(() => {
          pending = undefined;
        });
      return pending;
    }
    return {
      read,
      refresh,
      readable: () => readable,
      close: () => clearTimeout(expiry),
    };
  }
  const feeds = { buses: channel("buses"), arrivals: channel("arrivals") };
  function subscriber() {
    const client = createClient({
      url,
      socket: { reconnectStrategy: false, connectTimeout: 1500 },
      commandOptions: { timeout: 2000, rejectInFlight: true },
    });
    client.on("error", () => {
      if (!stopped && sub === client) {
        subscribed = false;
        monitor.transition("subscription", "all", false);
      }
    });
    return client;
  }
  let sub: ReturnType<typeof subscriber> | undefined;
  let subscribed = false;
  let syncing = false;
  async function sync() {
    if (stopped || syncing) return;
    syncing = true;
    if (!subscribed || !sub?.isReady) {
      const finish = monitor.start("subscription", "all");
      try {
        subscribed = false;
        if (sub?.isOpen) sub.destroy();
        sub = subscriber();
        await sub.connect();
        for (const name of names) {
          await sub.subscribe(store.key(name) + ":updated", () => {
            void feeds[name].refresh();
          });
        }
        subscribed = true;
        if (!stopped) finish(true);
      } catch {
        subscribed = false;
        if (!stopped) finish(false);
      }
    }
    // Subscribe before reading, and reconcile periodically to repair lost hints.
    if (!stopped) await Promise.all(names.map((name) => feeds[name].refresh()));
    syncing = false;
  }
  return {
    sync,
    snapshot() {
      const now = Date.now() / 1000;
      return {
        version,
        now,
        buses: feeds.buses.read(now),
        arrivals: feeds.arrivals.read(now),
      };
    },
    health() {
      const now = Date.now() / 1000;
      const redis = feeds.buses.readable() && feeds.arrivals.readable();
      const streaming = Boolean(subscribed && sub?.isReady);
      const buses = feeds.buses.read(now)?.timestamp ?? null;
      const arrivals = feeds.arrivals.read(now)?.timestamp ?? null;
      return {
        ok: redis && streaming && buses !== null && arrivals !== null,
        redis,
        streaming,
        buses,
        arrivals,
      };
    },
    close() {
      stopped = true;
      for (const name of names) feeds[name].close();
      if (sub?.isOpen) sub.destroy();
      store.close();
    },
  };
}
