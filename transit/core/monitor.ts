import { Counter, Gauge, Histogram, Registry } from "@prometheus-io/client";
import type { ServerResponse } from "node:http";
import type { Feeds } from "./contracts.ts";

type Feed = keyof Feeds;
type Operation =
  "tripshot" | "redis_write" | "redis_read" | "subscription" | "snapshot";
type Component = Operation | "feed";

export function createMonitor(
  service: "worker" | "api",
  log = (line: string) => console.error(line),
) {
  const registry = new Registry();
  registry.setDefaultLabels({ service });
  const registers = [registry];
  const duration = new Histogram({
    name: "transit_operation_duration_seconds",
    help: "Completed operations including failures",
    labelNames: ["operation", "feed", "outcome"],
    buckets: [0.005, 0.025, 0.1, 0.5, 1, 2, 5, 10],
    registers,
  });
  const counter = new Counter({
    name: "transit_sse_total",
    help: "Stream connections, departures, slow client drops and broadcast events",
    labelNames: ["event"],
    registers,
  });
  const clients = new Gauge({
    name: "transit_sse_clients",
    help: "Open event streams",
    registers,
  });
  const ready = new Gauge({
    name: "transit_ready",
    help: "All required dependencies and feeds are ready",
    registers,
  });
  const available = new Gauge({
    name: "transit_feed_available",
    help: "Fresh snapshot available, including an empty snapshot",
    labelNames: ["feed"],
    registers,
  });
  const age = new Gauge({
    name: "transit_feed_age_seconds",
    help: "Age of latest fresh provider header",
    labelNames: ["feed"],
    registers,
  });
  const rows = new Gauge({
    name: "transit_feed_rows",
    help: "Usable rows at scrape time",
    labelNames: ["feed"],
    registers,
  });
  const transitions = new Counter({
    name: "transit_recoveries_total",
    help: "Transitions from failure to healthy",
    labelNames: ["component", "feed"],
    registers,
  });
  const states = new Map<string, { ok: boolean; since: number }>();
  function transition(
    component: Component,
    feed: Feed | "all",
    ok: boolean,
    reason?: string,
  ) {
    const key = component + ":" + feed;
    const before = states.get(key);
    if (before?.ok === ok) return;
    const now = Date.now();
    states.set(key, { ok, since: now });
    if (!before && ok) return;
    if (ok) transitions.inc({ component, feed });
    log(
      JSON.stringify({
        time: new Date(now).toISOString(),
        service,
        component,
        feed,
        event: ok ? "recovered" : "unavailable",
        reason: ok ? undefined : reason,
        outageMs: ok && before ? now - before.since : undefined,
      }),
    );
  }
  function start(operation: Operation, feed: Feed | "all") {
    const finish = duration.startTimer({ operation, feed });
    return (ok: boolean, reason?: string) => {
      finish({ outcome: ok ? "ok" : "error" });
      transition(operation, feed, ok, reason);
    };
  }
  function report(feed: Feed, timestamp: number | null, count: number | null) {
    available.set({ feed }, Number(count !== null));
    if (timestamp === null || count === null) {
      age.remove({ feed });
      rows.remove({ feed });
    } else {
      age.set({ feed }, Math.max(0, Date.now() / 1000 - timestamp));
      rows.set({ feed }, count);
    }
  }
  async function metrics(
    res: ServerResponse,
    ok: boolean,
    connections?: number,
  ) {
    ready.set(Number(ok));
    if (connections !== undefined) clients.set(connections);
    try {
      const text = await registry.metrics();
      res
        .writeHead(200, {
          "Content-Type": registry.contentType,
          "Cache-Control": "no-store",
        })
        .end(text);
    } catch {
      res.writeHead(500).end();
    }
  }
  return {
    start,
    transition,
    report,
    metrics,
    stream(event: "open" | "close" | "slow_drop" | Feed) {
      counter.inc({ event });
    },
  };
}
export type Monitor = ReturnType<typeof createMonitor>;
