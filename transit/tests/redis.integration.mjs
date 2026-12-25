import { test } from "node:test";
import assert from "node:assert/strict";
import { randomUUID } from "node:crypto";
import { createClient } from "@redis/client";
import { createStore } from "../ingestion/redis.ts";

const url = "redis://127.0.0.1:6391";
const seconds = () => Math.floor(Date.now() / 1000);
async function clients(t) {
  const version = "test-" + randomUUID();
  const a = createStore(url, version),
    b = createStore(url, version);
  const control = createClient({ url, socket: { reconnectStrategy: false } });
  await control.connect();
  t.after(async () => {
    a.close();
    b.close();
    try {
      await control.del([a.key("buses"), a.key("arrivals")]);
    } finally {
      control.destroy();
    }
  });
  return { a, b, control };
}
test("shared reads use the original expiry and filter individual rows", async (t) => {
  const { a, b, control } = await clients(t);
  const ts = seconds() - 60;
  assert.equal(await b.read("arrivals"), null);
  await a.write("arrivals", {
    timestamp: ts,
    arrivals: [
      { time: ts, at: ts + 10 },
      { time: ts - 31, at: ts + 200 },
      { time: ts, at: ts + 200 },
    ],
  });
  a.close();
  assert.deepEqual((await b.read("arrivals")).arrivals, [
    { time: ts, at: ts + 200 },
  ]);
  assert.equal(await control.expireTime(b.key("arrivals")), ts + 90);
  assert.equal(await b.read("buses"), null);
  await assert.rejects(
    b.write("arrivals", { timestamp: seconds() - 90, arrivals: [] }),
  );
  assert.equal((await b.read("arrivals")).timestamp, ts);
});
test("racing workers keep the newest snapshot and accept a later empty feed", async (t) => {
  const { a, b } = await clients(t);
  const ts = seconds() - 5;
  await Promise.all([
    a.write("buses", { timestamp: ts, buses: [] }),
    b.write("buses", {
      timestamp: ts + 1,
      buses: [{ id: "fixture", time: ts }],
    }),
  ]);
  assert.equal(await a.write("buses", { timestamp: ts, buses: [] }), false);
  assert.equal((await a.read("buses")).buses[0].id, "fixture");
  await a.write("buses", { timestamp: ts + 2, buses: [] });
  assert.deepEqual((await b.read("buses")).buses, []);
});
test(
  "only newer feed timestamps notify subscribers",
  { timeout: 5000 },
  async (t) => {
    const { a, b, control } = await clients(t);
    const sub = control.duplicate();
    await sub.connect();
    t.after(() => sub.destroy());
    const ts = seconds() - 5;
    const events = [];
    const done = Promise.withResolvers();
    await sub.subscribe(a.key("buses") + ":updated", (msg) => {
      events.push(Number(msg));
      if (Number(msg) === ts + 1) done.resolve();
    });
    const snap = { timestamp: ts, buses: [] };
    assert.equal(await a.write("buses", snap), true);
    assert.equal(await b.write("buses", snap), false);
    await b.write("buses", { ...snap, timestamp: ts + 1 });
    await done.promise;
    assert.deepEqual(events, [ts, ts + 1]);
    assert.equal((await a.read("buses")).timestamp, ts + 1);
  },
);
test("a disconnected reader reconnects without polling TripShot", async (t) => {
  const { a, b, control } = await clients(t);
  const ts = seconds();
  await a.write("buses", { timestamp: ts, buses: [] });
  await b.read("buses");
  b.close();
  assert.equal((await b.read("buses")).timestamp, ts);
  await control.hSet(
    a.key("buses"),
    "data",
    JSON.stringify({ timestamp: ts - 91, buses: [] }),
  );
  assert.equal(await b.read("buses"), null);
});
test("Redis shares only the pair decision with the unchanged active bus", async (t) => {
  const { a, b } = await clients(t);
  const time = seconds();
  const row = { time, id: "fixture", label: "4057", identity: "paired" };
  await a.write("buses", { timestamp: time, buses: [row] });
  assert.deepEqual((await b.read("buses")).buses, [row]);
});
