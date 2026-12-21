import test from "node:test";
import assert from "node:assert/strict";
import { randomUUID } from "node:crypto";
import { once } from "node:events";
import { createClient } from "@redis/client";
import { createStore } from "../ingestion/redis.ts";
import { createApi } from "../api/server.ts";

const url = "redis://127.0.0.1:6391";
const now = () => Math.floor(Date.now() / 1000);
async function setup(t, seed, limit) {
  const version = "test-" + randomUUID();
  const store = createStore(url, version);
  const control = createClient({ url, socket: { reconnectStrategy: false } });
  await control.connect();
  t.after(async () => {
    store.close();
    try {
      await control.del([store.key("buses"), store.key("arrivals")]);
    } finally {
      control.destroy();
    }
  });
  if (seed) await seed(store);
  const api = await createApi(url, version, limit);
  t.after(() => api.close());
  api.server.listen(0, "127.0.0.1");
  await once(api.server, "listening");
  const base = "http://127.0.0.1:" + api.server.address().port;
  const get = (path, options) => fetch(base + path, options);
  async function open(stop = "") {
    const res = await get("/v1/events" + stop, {
      signal: AbortSignal.timeout(10000),
    });
    assert.match(res.headers.get("content-type"), /^text\/event-stream/);
    const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
    t.after(() => reader.cancel().catch(() => {}));
    let buf = "";
    async function next() {
      while (!buf.includes("\n\n")) {
        const { value, done } = await reader.read();
        assert.equal(done, false);
        buf += value;
      }
      const i = buf.indexOf("\n\n");
      const frame = buf.slice(0, i);
      buf = buf.slice(i + 2);
      const [, event, data] = frame.match(/event: (\w+)\ndata: (.+)/);
      return { event, data: JSON.parse(data) };
    }
    return { next, close: () => reader.cancel() };
  }
  return { store, control, open, get, version };
}

test("snapshot distinguishes missing, empty and partial live feeds", async (t) => {
  const { open, get, store, version } = await setup(t);
  assert.equal((await get("/health")).status, 503);
  assert.equal((await get("/v1/snapshot")).status, 503);
  assert.equal((await get("/v1/snapshot", { method: "POST" })).status, 405);
  assert.equal((await get("/bad")).status, 404);
  const stream = await open();
  const first = await stream.next();
  assert.equal(first.event, "snapshot");
  assert.equal(first.data.version, version);
  assert.equal(first.data.buses, null);
  await store.write("buses", { timestamp: now(), buses: [] });
  assert.equal((await stream.next()).event, "buses");
  const res = await get("/v1/snapshot");
  assert.equal(res.status, 200);
  assert.match(res.headers.get("cache-control"), /no-store/);
  const body = await res.json();
  assert.deepEqual(body.buses.buses, []);
  assert.equal(body.arrivals, null);
});
test("two streams share one subscriber and reconnections start at current state", async (t) => {
  const stamp = now() - 5;
  const { store, control, get, open } = await setup(t, async (s) => {
    await s.write("buses", { timestamp: stamp, buses: [] });
    await s.write("arrivals", { timestamp: stamp, arrivals: [] });
  });
  const a = await open(),
    b = await open();
  for (const s of [a, b])
    assert.equal((await s.next()).data.buses.timestamp, stamp);
  const health = await (await get("/health")).json();
  assert.equal(health.ok, true);
  assert.equal(health.clients, 2);
  const channel = store.key("buses") + ":updated";
  assert.deepEqual(await control.sendCommand(["PUBSUB", "NUMSUB", channel]), [
    channel,
    1,
  ]);
  await store.write("arrivals", {
    timestamp: stamp + 1,
    arrivals: [{ time: stamp, at: stamp + 50 }],
  });
  for (const s of [a, b]) {
    const event = await s.next();
    assert.equal(event.event, "arrivals");
    assert.equal(event.data.arrivals.length, 1);
  }
  await a.close();
  await store.write("buses", { timestamp: stamp + 2, buses: [] });
  assert.equal((await b.next()).event, "buses");
  const c = await open();
  const snapshot = await c.next();
  assert.equal(snapshot.event, "snapshot");
  assert.equal(snapshot.data.buses.timestamp, stamp + 2);
  assert.equal(snapshot.data.arrivals.timestamp, stamp + 1);
});
test("expiry clears only the affected feed without a Redis notification", async (t) => {
  const { open, get } = await setup(t, async (s) => {
    await s.write("buses", { timestamp: now() - 88, buses: [] });
    await s.write("arrivals", { timestamp: now(), arrivals: [] });
  });
  const stream = await open();
  assert.ok((await stream.next()).data.buses);
  assert.deepEqual(await stream.next(), { event: "buses", data: null });
  const health = await (await get("/health")).json();
  assert.equal(health.ok, false);
  assert.ok(health.arrivals);
});
test("periodic reconciliation repairs a missed publish", async (t) => {
  const { store, control, open } = await setup(t);
  const stream = await open();
  await stream.next();
  const timestamp = now();
  await control.hSet(
    store.key("buses"),
    "data",
    JSON.stringify({ timestamp, buses: [] }),
  );
  const update = await stream.next();
  assert.equal(update.event, "buses");
  assert.equal(update.data.timestamp, timestamp);
});

test("probes distinguish liveness, readiness and recovery from corrupt cache state", async (t) => {
  const { get, open, store, control } = await setup(t);
  const metric = async () => {
    const res = await get("/metrics");
    assert.equal(res.status, 200);
    assert.match(res.headers.get("content-type"), /text\/plain/);
    return res.text();
  };
  assert.equal((await get("/live")).status, 200);
  assert.equal((await get("/health")).status, 503);
  assert.match(await metric(), /transit_ready\{.*\} 0/);
  const stream = await open();
  await stream.next();
  const stamp = now() - 2;
  await store.write("buses", { timestamp: stamp, buses: [] });
  await stream.next();
  await store.write("arrivals", { timestamp: stamp, arrivals: [] });
  await stream.next();
  const ready = await metric();
  assert.match(ready, /transit_sse_clients\{.*\} 1/);
  assert.match(ready, /transit_ready\{.*\} 1/);
  assert.match(ready, /transit_feed_rows\{.*feed="buses".*\} 0/);
  const key = store.key("buses");
  await control.hSet(key, "data", "private-broken-record");
  await control.publish(key + ":updated", "ignored");
  assert.deepEqual(await stream.next(), { event: "buses", data: null });
  const broken = await metric();
  assert.doesNotMatch(broken, /private-broken-record/);
  assert.match(
    broken,
    /transit_operation_duration_seconds_count\{.*redis_read.*buses.*error.*\} 1/,
  );
  assert.doesNotMatch(broken, /transit_feed_rows\{.*feed="buses"/);
  assert.equal((await get("/live")).status, 200);
  assert.equal((await get("/health")).status, 503);
  await store.write("buses", { timestamp: stamp + 1, buses: [] });
  assert.equal((await stream.next()).event, "buses");
  assert.equal((await get("/health")).status, 200);
  assert.match(
    await metric(),
    /transit_recoveries_total\{.*redis_read.*buses.*\} 1/,
  );
});

test("stop subscriptions isolate snapshots and replace a cleared board", async (t) => {
  const { open, get, store } = await setup(t);
  const ts = now() - 5;
  const stop = "08abc1a6-4745-4484-a4c5-825fb876884e";
  const call = {
    stop,
    at: ts + 120,
    time: ts,
    id: "a",
    trip: "fixture",
    pattern: 0,
    route: "B",
    label: null,
  };
  await store.write("arrivals", {
    timestamp: ts,
    arrivals: [call, { ...call, stop: "10071" }],
  });
  assert.equal((await get("/v1/events?stop=invalid")).status, 400);
  const a = await open("?stop=" + stop),
    b = await open("?stop=10071");
  const snap = await a.next();
  assert.deepEqual(snap.data.arrivals.arrivals, [call]);
  assert.equal((await b.next()).data.arrivals.arrivals.length, 1);
  await store.write("arrivals", {
    timestamp: ts + 1,
    arrivals: [{ ...call, time: ts + 1 }],
  });
  const update = await a.next();
  assert.equal(update.event, "patch");
  assert.deepEqual(update.data.rows, [[0, call.at, ts + 1]]);
  assert.deepEqual((await b.next()).data.rows, []);
});

test("stream admission limit rejects excess clients without breaking polling", async (t) => {
  const { open, get } = await setup(
    t,
    async (s) => s.write("buses", { timestamp: now(), buses: [] }),
    1,
  );
  const stream = await open();
  await stream.next();
  const res = await get("/v1/events");
  assert.equal(res.status, 503);
  assert.equal(res.headers.get("retry-after"), "15");
  assert.equal((await get("/v1/snapshot")).status, 200);
});

test("trip disruptions survive Redis and remain off stop-specific SSE", async (t) => {
  const stamp = now() - 2;
  const notice = {
    kind: "canceled",
    route: "LX",
    trip: "abc",
    time: stamp,
    pattern: 0,
  };
  const { open, get } = await setup(t, async (store) =>
    store.write("arrivals", {
      timestamp: stamp,
      arrivals: [],
      notices: [notice],
    }),
  );
  const full = await (await get("/v1/snapshot")).json();
  assert.deepEqual(full.arrivals.notices, [notice]);
  const scoped = await open("?stop=10071");
  assert.equal((await scoped.next()).data.arrivals.notices, undefined);
});
