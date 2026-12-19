import { useEffect, useState } from "react";
import type { Point, Prediction } from "./network";
export type Vehicle = {
  id: string;
  label: string | null;
  route: string;
  point: Point;
  time: number;
  pattern: number;
};
type Feeds = { buses: Vehicle; arrivals: Prediction };
type State<T> = {
  status: "loading" | "ready" | "offline";
  rows: T[];
  now: number;
  sampledAt: number;
};
function useFeed<K extends keyof Feeds>(key: K) {
  const initial: State<Feeds[K]> = {
    status: "loading",
    rows: [],
    now: 0,
    sampledAt: 0,
  };
  const [state, set] = useState(initial);
  useEffect(() => {
    let request: AbortController | undefined;
    let timer: number, expiry: number;
    function reset() {
      request?.abort();
      clearTimeout(timer);
    }
    async function refresh() {
      reset();
      if (document.hidden) {
        clearTimeout(expiry);
        set(initial);
        return;
      }
      const controller = new AbortController();
      request = controller;
      const start = performance.now();
      try {
        const res = await fetch(
          key === "buses" ? "/api/vehicles" : "/api/arrivals",
          {
            cache: "no-store",
            signal: AbortSignal.any([
              controller.signal,
              AbortSignal.timeout(9000),
            ]),
          },
        );
        if (!res.ok) throw Error();
        const data: { now: number; timestamp: number } & Record<K, Feeds[K][]> =
          await res.json();
        if (controller.signal.aborted) return;
        // Age against the server clock, including time spent in transit.
        function publish() {
          const sampledAt = performance.now();
          const now = data.now + (sampledAt - start) / 1000;
          const rows = data[key].filter(
            (b) => now - b.time < 90 && (!("at" in b) || b.at > now),
          );
          const left =
            90 + Math.min(data.timestamp, ...rows.map((b) => b.time)) - now;
          if (!(left > 0)) {
            set({ status: "offline", rows: [], now: 0, sampledAt: 0 });
            return;
          }
          set({ status: "ready", rows, now, sampledAt });
          expiry = window.setTimeout(publish, Math.ceil(left * 1000));
        }
        clearTimeout(expiry);
        publish();
        timer = window.setTimeout(refresh, 15000);
      } catch {
        if (controller.signal.aborted) return;
        clearTimeout(expiry);
        set({ status: "offline", rows: [], now: 0, sampledAt: 0 });
        timer = window.setTimeout(refresh, 30000);
      }
    }
    document.addEventListener("visibilitychange", refresh);
    refresh();
    return () => {
      reset();
      clearTimeout(expiry);
      document.removeEventListener("visibilitychange", refresh);
    };
  }, [key]);
  return state;
}
export function useVehicles() {
  const { status, rows } = useFeed("buses");
  return { status, buses: rows };
}
// The feed expires independently of the UI. A countdown only needs a render
// when a displayed minute changes or a Due prediction leaves the board.
export function useArrivals(stop: string | null, route?: string) {
  const feed = useFeed("arrivals");
  const [, advance] = useState(0);
  const now =
    feed.status === "ready"
      ? feed.now + (performance.now() - feed.sampledAt) / 1000
      : 0;
  let change = Infinity;
  if (stop) {
    for (const p of feed.rows) {
      if (p.stop !== stop || (route && route !== p.route) || p.at <= now)
        continue;
      const remaining = p.at - now;
      change = Math.min(change, remaining % 60);
    }
  }
  useEffect(() => {
    if (!Number.isFinite(change)) return;
    const timer = setTimeout(
      () => advance((t) => t + 1),
      Math.ceil(change * 1000) + 1,
    );
    return () => clearTimeout(timer);
  }, [change]);
  return { ...feed, now };
}
