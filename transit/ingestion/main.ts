import { createServer } from "node:http";
import { once } from "node:events";
import { load as vehicles } from "../core/vehicles.ts";
import { load as predictions } from "../core/arrivals.ts";
import { createFeed } from "./feed.ts";
import { createStore } from "./redis.ts";
import { identityGuard } from "./identities.ts";
import { createFleet } from "./fleet.ts";
import network from "../app/gtfs.json" with { type: "json" };
import { createMonitor } from "../core/monitor.ts";

import { fixture } from "../scripts/load-profile.mjs";
import type { Snapshot } from "../core/contracts.ts";

const demo = network.sha256 === "synthetic";
if (
  !demo &&
  process.env.TRANSIT_SHARED_ONLY === "1" &&
  process.env.TRANSIT_ALLOW_COLLECTION !== "yes"
)
  throw Error("Collection disabled in deployment mode");

const monitor = createMonitor("worker");
const url = process.env.TRANSIT_REDIS_URL;
const store = url ? createStore(url) : null;
const fleet =
  demo || process.env.TRANSIT_DISABLE_FLEET === "yes" ? null : createFleet();
const checkIds = identityGuard(
  demo ? "" : process.env.TRANSIT_FLEET_REFERENCES,
);
const buses = createFeed(
  "buses",
  demo
    ? async () =>
        fixture(Math.floor(Date.now() / 1000)).buses as Snapshot<"buses">
    : async (signal) => checkIds(await vehicles(signal, fleet?.observe)),
  Date.now,
  store?.write,
  monitor,
);
const arrivals = createFeed(
  "arrivals",
  demo
    ? async () =>
        fixture(Math.floor(Date.now() / 1000)).arrivals as Snapshot<"arrivals">
    : (signal) => predictions(signal, fleet?.observe),
  Date.now,
  store?.write,
  monitor,
);
const feeds = [buses, arrivals];
const controller = new AbortController();
const stop = () => controller.abort();
process.once("SIGINT", stop);
process.once("SIGTERM", stop);

function health() {
  const gps = buses.health(),
    eta = arrivals.health();
  return {
    version: network.sha256,
    fleet: fleet?.status() ?? "disabled",
    ok: [gps, eta].every(
      (f) =>
        f.status === "ok" &&
        (!store || f.redis === "published" || f.redis === "already-current"),
    ),
    buses: gps,
    arrivals: eta,
  };
}

async function watch() {
  // Local diagnostics only. Reading health never triggers upstream requests.
  const server = createServer((req, res) => {
    res.setHeader("Cache-Control", "no-store");
    if (
      req.headers.host !== "127.0.0.1:4190" &&
      req.headers.host !== "localhost:4190"
    ) {
      res.writeHead(403).end();
      return;
    }
    if (req.method === "GET" && req.url === "/live") {
      res
        .writeHead(200, { "Content-Type": "application/json" })
        .end('{"live":true}');
      return;
    }
    if (req.method === "GET" && req.url === "/metrics") {
      const report = health();
      for (const key of ["buses", "arrivals"] as const) {
        const feed = report[key];
        monitor.report(key, feed.timestamp, feed.count);
      }
      void monitor.metrics(res, report.ok);
      return;
    }
    if (req.method !== "GET" || req.url !== "/health") {
      res.writeHead(404).end();
      return;
    }
    const report = health();
    res.writeHead(report.ok ? 200 : 503, {
      "Content-Type": "application/json",
      "Cache-Control": "no-store",
    });
    res.end(JSON.stringify(report));
  });
  server.listen(4190, "127.0.0.1");
  await once(server, "listening");
  console.log("Ingestion health at http://127.0.0.1:4190/health");
  try {
    await Promise.all(feeds.map((feed) => feed.run(controller.signal)));
  } finally {
    stop();
    server.close();
    server.closeAllConnections();
  }
}

try {
  const args = process.argv.slice(2);
  if (args.length === 1 && args[0] === "--watch") {
    await watch();
  } else if (!args.length || (args.length === 1 && args[0] === "--once")) {
    await Promise.all(feeds.map((feed) => feed.poll(controller.signal)));
    const report = health();
    console.log(JSON.stringify(report));
    if (!report.ok) process.exitCode = 1;
  } else {
    console.error("Usage: npm run ingest -- [--once|--watch]");
    process.exitCode = 2;
  }
} finally {
  fleet?.close();
  store?.close();
}
