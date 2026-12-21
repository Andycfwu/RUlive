import { useEffect, useState } from "react";
import type { Feeds, ResponseData } from "../core/contracts";
import { applyPatch } from "../core/patch";
import network from "./gtfs.json";
export type { Vehicle } from "../core/contracts";
type State<T> = {
  status: "loading" | "ready" | "offline";
  rows: T[];
  now: number;
  sampledAt: number;
};
function empty<T>(status: "loading" | "offline" = "loading"): State<T> {
  return { status, rows: [], now: 0, sampledAt: 0 };
}

function channel<K extends keyof Feeds>(
  key: K,
  stop: string,
  set: (state: State<Feeds[K]>) => void,
) {
  let request: AbortController | undefined;
  let retry: number | undefined, expiry: number | undefined;
  let latest = 0;
  function stopPoll() {
    request?.abort();
    request = undefined;
    clearTimeout(retry);
    retry = undefined;
  }
  function accept(data: ResponseData<K>, start: number) {
    if (
      !Number.isFinite(data?.now) ||
      !Number.isFinite(data.timestamp) ||
      !Array.isArray(data[key]) ||
      data.timestamp <= data.now - 90 ||
      data.timestamp > data.now + 15
    )
      throw Error("Invalid feed");
    if (data.timestamp < latest) return false;
    latest = data.timestamp;
    function publish() {
      const sampledAt = performance.now();
      const now = data.now + (sampledAt - start) / 1000;
      const rows = data[key].filter(
        (b) => now - b.time < 90 && (!("at" in b) || b.at > now),
      );
      const left =
        90 + Math.min(data.timestamp, ...rows.map((b) => b.time)) - now;
      if (!(left > 0)) {
        latest = 0;
        set(empty("offline"));
        return;
      }
      set({ status: "ready", rows, now, sampledAt });
      expiry = window.setTimeout(publish, Math.ceil(left * 1000));
    }
    clearTimeout(expiry);
    publish();
    return true;
  }
  async function poll() {
    retry = undefined;
    const controller = new AbortController();
    request = controller;
    const start = performance.now();
    try {
      const res = await fetch(
        key === "buses" ? "/api/vehicles" : "/api/arrivals",
        {
          cache: "no-store",
          headers: key === "arrivals" ? { "x-transit-stop": stop } : undefined,
          signal: AbortSignal.any([
            controller.signal,
            AbortSignal.timeout(9000),
          ]),
        },
      );
      if (!res.ok) throw Error();
      const data = await res.json();
      if (controller.signal.aborted) return;
      if (data.version !== undefined && data.version !== network.sha256)
        throw Error("Schedule changed");
      accept(data, start);
      retry = window.setTimeout(poll, 15000);
    } catch {
      if (controller.signal.aborted) return;
      if (!latest) set(empty("offline"));
      retry = window.setTimeout(poll, 30000);
    } finally {
      if (request === controller) request = undefined;
    }
  }
  function fallback() {
    if (!request && retry === undefined) void poll();
  }
  function update(data: ResponseData<K> | null) {
    if (data === null) {
      // A missing stream feed should not erase a fresh polling result.
      if (request || retry !== undefined) return;
      clearTimeout(expiry);
      latest = 0;
      set(empty("offline"));
      fallback();
      return;
    }
    if (accept(data, performance.now())) stopPoll();
    else fallback();
  }
  function reset(visible = true) {
    stopPoll();
    clearTimeout(expiry);
    latest = 0;
    if (visible) set(empty());
  }
  return { fallback, update, reset };
}

export function useRealtime(stop: string) {
  const [gps, setGps] = useState(empty<Feeds["buses"]>);
  const [arrivals, setArrivals] = useState(empty<Feeds["arrivals"]>);
  useEffect(() => {
    const buses = channel("buses", stop, setGps),
      eta = channel("arrivals", stop, setArrivals);
    let source: EventSource | undefined;
    let timer: number;
    let attempts = 0;
    function disconnect() {
      clearTimeout(timer);
      source?.close();
      source = undefined;
    }
    function fallback() {
      disconnect();
      buses.fallback();
      eta.fallback();
      if (typeof EventSource !== "undefined")
        timer = window.setTimeout(
          connect,
          Math.min(60000, 15000 * 2 ** Math.min(attempts++, 2)) *
            (0.8 + 0.4 * Math.random()),
        );
    }
    function connect() {
      if (document.hidden) return;
      if (typeof EventSource === "undefined") return fallback();
      let stream: EventSource;
      try {
        stream = new EventSource(
          "/api/events?stop=" + encodeURIComponent(stop),
        );
      } catch {
        return fallback();
      }
      source = stream;
      let initialized = false;
      let board: ResponseData<"arrivals"> | null = null;
      timer = window.setTimeout(fallback, 2500);
      stream.onerror = () => {
        if (source === stream) fallback();
      };
      for (const event of [
        "snapshot",
        "buses",
        "arrivals",
        "patch",
        "heartbeat",
      ]) {
        stream.addEventListener(event, (message) => {
          if (source !== stream) return;
          try {
            const data = JSON.parse((message as MessageEvent).data);
            if (event === "snapshot") {
              if (data.version !== network.sha256)
                throw Error("Schedule mismatch");
              buses.update(data.buses);
              board = data.arrivals;
              eta.update(board);
              initialized = true;
              attempts = 0;
            } else if (!initialized) throw Error("Missing snapshot");
            else if (event === "buses") buses.update(data);
            else if (event === "arrivals" || event === "patch") {
              board = event === "patch" ? applyPatch(board, data) : data;
              eta.update(board);
            }
            // Detect a silent socket even when both feeds are idle.
            clearTimeout(timer);
            timer = window.setTimeout(fallback, 35000);
          } catch {
            fallback();
          }
        });
      }
    }
    function visibility() {
      disconnect();
      buses.reset();
      eta.reset();
      connect();
    }
    document.addEventListener("visibilitychange", visibility);
    connect();
    return () => {
      document.removeEventListener("visibilitychange", visibility);
      disconnect();
      buses.reset(false);
      eta.reset(false);
    };
  }, [stop]);
  return {
    feed: {
      status: gps.status,
      buses: gps.rows,
      clockOffset: gps.now - gps.sampledAt / 1000,
    },
    arrivals,
  };
}
// The feed expires independently of the UI. A countdown only needs a render
// when a displayed minute changes or a Due prediction leaves the board.
export function useArrivals(
  feed: State<Feeds["arrivals"]>,
  stop: string | null,
  route?: string,
) {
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
