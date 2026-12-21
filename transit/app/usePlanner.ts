import { useEffect, useState } from "react";
import type { PlanningFeed } from "../core/planningFeed";
import {
  freshSample,
  nextExpiry,
  observationLifetime,
  Timetable,
} from "../core/timetable";
import network from "./gtfs.json";
import { routes, stops } from "./network";

let tablePromise: Promise<Timetable> | undefined;
function loadTable() {
  tablePromise ??= fetch("/timetable-v1.json", {
    signal: AbortSignal.timeout(15000),
  })
    .then(async (r) => {
      if (!r.ok) throw Error("No timetable");
      return new Timetable(await r.json(), network.sha256, routes, stops);
    })
    .catch((e) => {
      tablePromise = undefined;
      throw e;
    });
  return tablePromise;
}
type Sample = { feed: PlanningFeed; received: number };
const observers = new Set<(s?: Sample) => void>();
let current: Sample | undefined;
let request: AbortController | undefined;
let timer: number | undefined;
function publish(value?: Sample) {
  current = value;
  observers.forEach((listener) => listener(value));
}
async function refresh() {
  if (document.hidden || !observers.size || request) return;
  const controller = new AbortController();
  request = controller;
  const received = performance.now();
  try {
    const r = await fetch("/api/planning", {
      cache: "no-store",
      signal: AbortSignal.any([controller.signal, AbortSignal.timeout(8000)]),
    });
    if (!r.ok) throw Error("No shared data");
    const feed: PlanningFeed = await r.json();
    if (controller.signal.aborted) return;
    if (
      feed.version !== network.sha256 ||
      !Number.isFinite(feed.now) ||
      !freshSample(feed.timestamp, feed.now) ||
      !Array.isArray(feed.updates) ||
      !feed.updates.every(
        (g) =>
          Array.isArray(g) &&
          typeof g[0] === "string" &&
          Array.isArray(g[2]) &&
          g[2].length % 4 === 0,
      ) ||
      !Array.isArray(feed.notices) ||
      !feed.notices.every(
        (n) =>
          n &&
          typeof n.trip === "string" &&
          (n.kind === "skipped" || n.kind === "canceled"),
      )
    )
      throw Error("Invalid planner data");
    if (!current || current.feed.timestamp < feed.timestamp)
      publish({ feed, received });
  } catch {
    // A missed poll doesn't restore a canceled trip while its notice is fresh.
    if (
      !controller.signal.aborted &&
      current &&
      elapsed(current) >= observationLifetime
    )
      publish();
  } finally {
    if (controller === request) {
      request = undefined;
      timer = window.setTimeout(refresh, 15000);
    }
  }
}
function elapsed(s: Sample) {
  return (
    s.feed.now - s.feed.timestamp + (performance.now() - s.received) / 1000
  );
}
function reset() {
  request?.abort();
  request = undefined;
  window.clearTimeout(timer);
  publish();
  if (!document.hidden && observers.size) void refresh();
}

// Switching between a map, a saved trip and alerts can briefly unmount
// the last viewer. Reuse only the unexpired part of the current poll cycle.
function remaining() {
  return current
    ? Math.max(
        0,
        Math.min(
          15000 - (performance.now() - current.received),
          1000 * (observationLifetime - elapsed(current)),
        ),
      )
    : 0;
}
function pause() {
  request?.abort();
  request = undefined;
  window.clearTimeout(timer);
  const wait = remaining();
  if (wait && !document.hidden)
    timer = window.setTimeout(() => publish(), wait);
  else publish();
}

// One short-lived reader for the planner, saved trips and opt-in alerts.
// The normal stop subscription and prediction expiry continue independently.
export function usePlanner(enabled: boolean) {
  const [table, setTable] = useState<Timetable>();
  const [failed, setFailed] = useState(false);
  const [attempt, retry] = useState(0);
  const [sample, setSample] = useState<Sample>();
  const [, advance] = useState(0);
  useEffect(() => {
    if (!enabled || table) return;
    let active = true;
    setFailed(false);
    loadTable().then(
      (t) => {
        if (active) setTable(t);
      },
      () => {
        if (active) setFailed(true);
      },
    );
    return () => {
      active = false;
    };
  }, [enabled, attempt, table]);
  useEffect(() => {
    if (!enabled || !table) return;
    observers.add(setSample);
    setSample(current);
    if (observers.size === 1) {
      document.addEventListener("visibilitychange", reset);
      window.clearTimeout(timer);
      const wait = remaining();
      if (wait && !document.hidden) timer = window.setTimeout(refresh, wait);
      else reset();
    }
    const tick = window.setInterval(() => {
      if (document.hidden) return;
      if (current && elapsed(current) >= observationLifetime) publish();
      advance((n) => n + 1);
    }, 5000);
    return () => {
      window.clearInterval(tick);
      observers.delete(setSample);
      if (!observers.size) {
        document.removeEventListener("visibilitychange", reset);
        pause();
      }
    };
  }, [enabled, table]);
  const active =
    enabled &&
    sample &&
    sample === current &&
    elapsed(sample) < observationLifetime
      ? sample
      : undefined;
  const now = Math.ceil(
    active
      ? active.feed.now + (performance.now() - active.received) / 1000
      : Date.now() / 1000,
  );
  // The regular countdown tick is deliberately coarse. Do not wait for it
  // to retire older calls inside a still-fresh snapshot.
  useEffect(() => {
    if (!active) return;
    const expiry = nextExpiry(active.feed, now);
    if (expiry === undefined) return;
    const deadline = active.received + 1000 * (expiry - active.feed.now);
    const id = window.setTimeout(
      () => {
        if (current !== active) return;
        if (elapsed(active) >= observationLifetime) publish();
        else advance((n) => n + 1);
      },
      Math.max(1, Math.ceil(deadline - performance.now())),
    );
    return () => window.clearTimeout(id);
  }, [active, now]);
  return {
    table,
    now,
    feed:
      active && freshSample(active.feed.timestamp, now)
        ? active.feed
        : undefined,
    failed,
    retry: () => retry((i) => i + 1),
  };
}
