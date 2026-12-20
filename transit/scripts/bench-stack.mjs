// Run through stdin in the isolated synthetic Linux Compose namespace.
// Check nginx's single-source ceiling separately from backend concurrency.
import { get } from "node:http";
import { setTimeout as sleep } from "node:timers/promises";
import { existsSync } from "node:fs";
import assert from "node:assert/strict";
import { applyPatch } from "./core/patch.ts";
import { p95 } from "./scripts/load-profile.mjs";
import network from "./app/gtfs.json" with { type: "json" };

assert.ok(existsSync("/.dockerenv") && process.platform === "linux");
assert.equal(network.sha256, "synthetic");
const count = Number(process.argv[2] ?? 500);
assert.ok([16, 100, 500, 750, 1000].includes(count));

async function health() {
  const report = await (
    await fetch("http://127.0.0.1:4191/health", {
      signal: AbortSignal.timeout(3000),
    })
  ).json();
  assert.ok(report.ok && report.version === "synthetic");
  return report.clients;
}
async function drained() {
  for (let i = 0; i < 50; i++) {
    if ((await health()) === 0) return;
    await sleep(200);
  }
  throw Error("Streams still open");
}
const cycles = Number(process.argv[3] ?? 1);
assert.ok(Number.isSafeInteger(cycles) && cycles >= 1 && cycles <= 41);
async function run(port, riders, batch, target = 1) {
  let gpsEvents = 0,
    patchEvents = 0;
  const requests = [];
  const latencies = [];
  const failures = [];
  const start = performance.now();
  let closed = false,
    paired = 0;
  function client(i) {
    const stop = String(10000 + (i % 27));
    const began = performance.now();
    let board,
      lastGps = 0,
      gps = 0,
      eta = 0,
      complete = false,
      failed = false;
    function fail(msg) {
      if (!closed && !failed) {
        failures.push(String(msg));
        failed = true;
      }
    }
    const req = get(
      {
        hostname: "127.0.0.1",
        port,
        path: "/api/events?stop=" + stop,
        agent: false,
      },
      (res) => {
        res.on("error", fail);
        res.on("close", () => fail("closed"));
        if (res.statusCode !== 200) {
          fail("HTTP " + res.statusCode);
          res.resume();
          return;
        }
        let pending = "";
        res.setEncoding("utf8");
        res.on("data", (chunk) => {
          pending += chunk;
          let end;
          while ((end = pending.indexOf("\n\n")) >= 0) {
            const message = pending.slice(0, end);
            pending = pending.slice(end + 2);
            const event = message.match(/^event: (.*)$/m)?.[1];
            if (!event || event === "heartbeat") continue;
            try {
              const data = JSON.parse(message.match(/^data: (.*)$/m)[1]);
              if (event === "snapshot") {
                assert.ok(
                  !board &&
                    data.version === "synthetic" &&
                    data.buses.buses.length === 30,
                );
                board = data.arrivals;
                lastGps = data.buses.timestamp;
                latencies.push(Math.ceil(performance.now() - began));
              } else if (event === "patch") {
                board = applyPatch(board, data);
                eta++;
                patchEvents++;
              } else if (event === "buses") {
                assert.equal(data.buses.length, 30);
                assert.ok(data.timestamp > lastGps);
                lastGps = data.timestamp;
                gps++;
                gpsEvents++;
              } else throw Error("Unexpected " + event);
              assert.ok(
                board.arrivals.length >= 55 &&
                  board.arrivals.every((row) => row.stop === stop),
              );
              if (gps >= target && eta >= target && !complete) {
                complete = true;
                paired++;
              }
            } catch (error) {
              fail(error);
            }
          }
        });
      },
    );
    req.on("error", fail);
    requests.push(req);
  }
  try {
    for (let i = 0; i < riders && !failures.length; i++) {
      if (i && i % batch === 0) await sleep(100);
      client(i);
    }
    while (
      !failures.length &&
      latencies.length < riders &&
      performance.now() - start < 20000
    )
      await sleep(50);
    let lastReport = performance.now();
    const rampMs = Math.ceil(performance.now() - start);
    if (!failures.length && (port === 8080 || riders === 1000)) {
      const extra = await fetch(
        "http://127.0.0.1:" + port + "/api/events?stop=10000",
        { signal: AbortSignal.timeout(4000) },
      );
      await extra.body?.cancel();
      assert.equal(extra.status, port === 8080 ? 429 : 503);
    }
    while (
      !failures.length &&
      paired < riders &&
      performance.now() - start < rampMs + target * 15000 + 12000
    ) {
      await sleep(100);
      if (target > 1 && performance.now() - lastReport >= 60000) {
        lastReport = performance.now();
        console.log(
          JSON.stringify({
            elapsedMs: Math.round(lastReport - start),
            clients: await health(),
            gpsEvents,
            patchEvents,
            errors: failures.length,
          }),
        );
      }
    }
    console.log(
      JSON.stringify({
        port,
        riders,
        batch,
        rampMs,
        snapshots: latencies.length,
        target,
        gpsEvents,
        patchEvents,
        elapsedMs: Math.round(performance.now() - start),
        p95Ms: p95(latencies),
        maxMs: Math.max(...latencies),
        paired,
        errors: failures.length,
        first: failures[0],
      }),
    );
    assert.equal(failures.length, 0);
    assert.equal(paired, riders);
    assert.equal(await health(), riders);
  } finally {
    closed = true;
    for (const req of requests) req.destroy();
    await drained();
  }
}
assert.equal(await health(), 0, "Use a dedicated rehearsal stack");
await run(8080, 16, 16);
if (count > 16) {
  await run(4188, count, 25);
  await run(4188, count, 50, cycles);
}
console.log("PASS all streams drained");
