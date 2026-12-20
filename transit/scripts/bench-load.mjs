// Only local, dedicated processes. Never start ingestion or request a polling route.
import { fork, spawn, execFileSync } from "node:child_process";
import { randomBytes } from "node:crypto";
import { existsSync } from "node:fs";
import { get } from "node:http";
import { setTimeout as sleep } from "node:timers/promises";
import { createStore } from "../ingestion/redis.ts";
import { maximum } from "./bench-stats.mjs";
import { fixture, p95, passed } from "./load-profile.mjs";

import { applyPatch } from "../core/patch.ts";
const levels = (process.env.RIDERS || "50,150,300,500").split(",").map(Number);
const rounds = Number(process.env.ROUNDS || 3);
const interval = Number(process.env.INTERVAL_MS || 3000);
if (!existsSync(".next/BUILD_ID")) throw Error("Run npm run build first");
if (
  !levels.length ||
  levels.length > 12 ||
  !levels.every((n) => Number.isInteger(n) && n > 0 && n <= 750) ||
  !Number.isInteger(rounds) ||
  rounds < 1 ||
  rounds > 121 ||
  !Number.isInteger(interval) ||
  interval < 2000 ||
  interval > 15000
)
  throw Error("Invalid test bounds");

const children = [];
const password = randomBytes(24).toString("hex");
const url = "redis://:" + password + "@127.0.0.1:6397";
const store = createStore(url, "synthetic");
let webPort;
function cleanup() {
  store.close();
  for (const child of children)
    if (child.exitCode === null && !child.killed) child.kill();
}
process.once("exit", cleanup);
for (const signal of ["SIGINT", "SIGTERM"])
  process.once(signal, () => process.exit(1));
function ready(child, event) {
  children.push(child);
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(Error("Startup timeout")), 20000);
    child.once("error", reject);
    child.once("exit", () => {
      clearTimeout(timer);
      reject(Error("Child exited during startup"));
    });
    event((value) => {
      clearTimeout(timer);
      resolve(value);
    });
  });
}
async function start() {
  const redis = spawn(
    existsSync(".preview/bin/redis-server")
      ? ".preview/bin/redis-server"
      : "redis-server",
    ["-"],
    { stdio: ["pipe", "pipe", "inherit"] },
  );
  redis.stdin.on("error", () => {});
  redis.stdin.end(
    'bind 127.0.0.1\nport 6397\nsave ""\nappendonly no\ndbfilename synthetic-' +
      password.slice(0, 12) +
      ".rdb\nrequirepass " +
      password +
      "\n",
  );
  await ready(redis, (done) =>
    redis.stdout.on("data", (chunk) => {
      if (chunk.includes("Ready to accept connections")) done();
    }),
  );
  for (const name of ["api", "web"]) {
    const child = fork("scripts/load-server.mjs", [name], {
      env: {
        ...process.env,
        NEXT_TELEMETRY_DISABLED: "1",
        TRANSIT_LOAD_TEST: "1",
        TRANSIT_REDIS_URL: url,
      },
    });
    const port = await ready(child, (done) => child.once("message", done));
    if (name === "web") webPort = port;
  }
}
const seconds = () => Math.floor(Date.now() / 1000);
async function publish(stamp) {
  const data = fixture(stamp);
  const result = await Promise.all(
    ["buses", "arrivals"].map((key) => store.write(key, data[key])),
  );
  if (!result.every(Boolean))
    throw Error("Expected increasing synthetic timestamps");
}
async function health() {
  const r = await fetch("http://127.0.0.1:4196/health", {
    redirect: "error",
    signal: AbortSignal.timeout(4500),
  });
  const data = await r.json();
  if (data.version !== "synthetic") throw Error("Unexpected API");
  return data;
}
async function waitUntil(predicate, limit) {
  const until = performance.now() + limit;
  while (!(await predicate()) && performance.now() < until) await sleep(25);
}
function sample() {
  const ids = [...children.map((c) => c.pid), process.pid];
  const rows = execFileSync("ps", ["-o", "pid=,rss=", "-p", ids.join(",")], {
    encoding: "utf8",
  })
    .trim()
    .split("\n");
  const rss = new Map(rows.map((s) => s.trim().split(/\s+/).map(Number)));
  if (rss.size !== ids.length) throw Error("A load test process stopped");
  return ids.map((pid) => Math.ceil(rss.get(pid) / 1024));
}

async function stage(riders, cycles) {
  const snapshots = [],
    buses = [],
    arrivals = [],
    updates = [],
    requests = [];
  const times = new Map();
  let updateBytes = 0;
  let bytes = 0,
    errors = 0,
    closing = false;
  const peak = [0, 0, 0, 0];
  function memory() {
    const usage = sample();
    usage.forEach((n, i) => (peak[i] = Math.max(peak[i], n)));
    if (usage.reduce((a, b) => a + b) > 1600)
      throw Error("Local benchmark memory ceiling exceeded");
  }
  const stamp = seconds();
  await publish(stamp);
  await waitUntil(async () => {
    const h = await health();
    return h.buses === stamp && h.arrivals === stamp;
  }, 3000);
  const initial = await health();
  if (initial.clients || initial.buses !== stamp || initial.arrivals !== stamp)
    throw Error("Dirty starting state");
  function open() {
    const stop = String(10000 + (requests.length % 27));
    let board;
    const started = performance.now();
    let snapshot = false,
      failed = false;
    const seen = new Set();
    function fail() {
      if (!failed && !closing) {
        failed = true;
        errors++;
      }
    }
    const request = get(
      {
        hostname: "127.0.0.1",
        port: webPort,
        path: "/api/events?stop=" + stop,
        agent: false,
        headers: { Accept: "text/event-stream" },
      },
      (res) => {
        res.on("close", fail);
        res.on("error", fail);
        if (
          res.statusCode !== 200 ||
          !res.headers["content-type"]?.startsWith("text/event-stream")
        ) {
          fail();
          res.resume();
          return;
        }
        let buffer = "";
        res.setEncoding("utf8");
        res.on("data", (chunk) => {
          bytes += Buffer.byteLength(chunk);
          buffer += chunk;
          let end;
          while ((end = buffer.indexOf("\n\n")) !== -1) {
            const frame = buffer.slice(0, end);
            buffer = buffer.slice(end + 2);
            const type = /event: (\w+)/.exec(frame)?.[1];
            if (type === "heartbeat") continue;
            // Verify full frames without simulating 1,500 JSON parsers on one thread.
            const sequence = Number(/"timestamp":(\d+)/.exec(frame)?.[1]);
            const token = type + ":" + sequence;
            if (
              seen.has(token) ||
              !["snapshot", "buses", "patch"].includes(type)
            ) {
              fail();
              continue;
            }
            seen.add(token);
            if (type !== "snapshot")
              updateBytes += Buffer.byteLength(frame) + 2;
            if (type !== "patch" && !frame.includes('"label":"2029"')) fail();
            if (type !== "buses") {
              try {
                const data = JSON.parse(
                  frame.slice(frame.indexOf("data: ") + 6),
                );
                board =
                  type === "snapshot" ? data.arrivals : applyPatch(board, data);
                const count = Number(stop) - 10000 < 15 ? 56 : 55;
                if (
                  board.timestamp !== sequence ||
                  board.arrivals.length !== count ||
                  board.arrivals.some(
                    (r) =>
                      r.stop !== stop ||
                      r.time !== sequence ||
                      !r.trip.startsWith("synthetic-"),
                  )
                )
                  fail();
              } catch {
                fail();
              }
            }
            if (type === "snapshot") {
              if (
                snapshot ||
                sequence !== stamp ||
                !frame.includes('"version":"synthetic"')
              )
                fail();
              snapshot = true;
              snapshots.push(Math.round(performance.now() - started));
            } else if (snapshot && times.has(sequence)) {
              const ms = Math.round(performance.now() - times.get(sequence));
              updates.push(ms);
              (type === "buses" ? buses : arrivals).push(ms);
            } else fail();
          }
        });
      },
    );
    request.on("error", fail);
    requests.push(request);
  }
  let connected = 0;
  const began = performance.now();
  let heldSince;
  let heldMs = 0;
  try {
    for (let i = 0; i < riders; i += 10) {
      for (let n = i; n < Math.min(riders, i + 10); n++) open();
      await sleep(50);
      if (errors) break;
      if (i % 100 === 0) memory();
    }
    await waitUntil(() => snapshots.length === riders || errors > 0, 3500);
    connected = (await health()).clients;
    heldSince = performance.now();
    await sleep(1100);
    memory();
    for (
      let n = 1;
      n <= cycles && !errors && snapshots.length === riders;
      n++
    ) {
      const start = performance.now();
      const seq = seconds();
      times.set(seq, start);
      await publish(seq);
      await waitUntil(
        () => updates.length === n * riders * 2 || errors > 0,
        Math.min(interval, 12000),
      );
      memory();
      if (updates.length !== n * riders * 2) break;
      if (cycles > 10 && (n % 4 === 1 || n === cycles))
        console.log(
          JSON.stringify({
            cycle: n,
            elapsedMs: Math.round(performance.now() - heldSince),
            updates: updates.length,
            errors,
            rssMiB: sample(),
          }),
        );
      if (n < cycles)
        await sleep(Math.max(0, interval - (performance.now() - start)));
    }
  } finally {
    if (heldSince) heldMs = Math.round(performance.now() - heldSince);
    closing = true;
    for (const req of requests) req.destroy();
  }
  await waitUntil(async () => (await health()).clients === 0, 5000);
  const remaining = (await health()).clients;
  const row = {
    riders,
    connected,
    snapshots: snapshots.length,
    heldMs,
    rampMs: heldSince ? Math.round(heldSince - began) : null,
    snapshotP95Ms: p95(snapshots),
    snapshotMaxMs: maximum(snapshots),
    updates: updates.length,
    expected: riders * cycles * 2,
    gpsP95Ms: p95(buses),
    etaP95Ms: p95(arrivals),
    updateP95Ms: p95(updates),
    updateMaxMs: maximum(updates),
    errors,
    remaining,
    pairBytes: Math.round(updateBytes / (riders * cycles)),
    MiB: Math.round(bytes / 1048576),
    peakMiB: { redis: peak[0], api: peak[1], web: peak[2], driver: peak[3] },
  };
  console.log(JSON.stringify({ ...row, pass: passed(row) }));
  return passed(row);
}
try {
  await start();
  console.log(
    JSON.stringify({
      synthetic: true,
      levels,
      rounds,
      interval,
      node: process.version,
    }),
  );
  for (const riders of levels) {
    await sleep(1050);
    try {
      if (await stage(riders, rounds)) continue;
    } catch (error) {
      console.error(
        JSON.stringify({
          riders,
          pass: false,
          incomplete: true,
          error: error.cause?.code ?? error.message,
        }),
      );
    }

    process.exitCode = 1;
    break;
  }
} finally {
  cleanup();
}
