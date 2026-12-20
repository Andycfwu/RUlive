import test from "node:test";
import assert from "node:assert/strict";
import { createFeed } from "../ingestion/feed.ts";

test("failed updates retain only usable rows until expiry and recover after backoff", async () => {
  let now = 1000,
    calls = 0;
  const signal = new AbortController().signal;
  const feed = createFeed(
    "arrivals",
    async () => {
      calls++;
      if (calls === 2) throw Error("offline");
      return {
        timestamp: now,
        arrivals: [
          { time: now, at: now + 10 },
          { time: now - 70, at: now + 200 },
        ],
      };
    },
    () => now * 1000,
  );
  assert.equal(feed.health().status, "starting");
  await feed.poll(signal);
  assert.equal(feed.health().count, 2);
  now = 1014;
  await feed.poll(signal);
  assert.equal(calls, 1);
  now = 1015;
  await feed.poll(signal);
  assert.equal(feed.health().status, "degraded");
  assert.equal(feed.health().count, 1);
  assert.equal(feed.health().lastSuccess, 1000);
  now = 1044;
  await feed.poll(signal);
  assert.equal(calls, 2);
  assert.deepEqual(feed.read().arrivals, []);
  now = 1090;
  assert.equal(feed.read(), null);
  assert.equal(feed.health().status, "unavailable");
  await feed.poll(signal);
  assert.equal(feed.health().failures, 0);
  assert.equal(feed.health().status, "ok");
  assert.equal(feed.health().count, 2);
});
test("a failed GPS request does not delay arrivals or trigger early retries", async () => {
  let now = 1000,
    calls = 0;
  const signal = new AbortController().signal;
  const gps = createFeed(
    "buses",
    async () => {
      calls++;
      throw Error("offline");
    },
    () => now * 1000,
  );
  const eta = createFeed(
    "arrivals",
    async () => ({ timestamp: now, arrivals: [] }),
    () => now * 1000,
  );
  for (now of [1000, 1015, 1029, 1030]) {
    await Promise.all([gps.poll(signal), eta.poll(signal)]);
    assert.equal(eta.health().status, "ok");
    assert.equal(gps.health().status, "unavailable");
    assert.equal(calls, now === 1030 ? 2 : 1);
  }
  assert.equal(eta.health().timestamp, 1030);
});
test("regressing and expired snapshots cannot overwrite state, fresh empty snapshots clear it", async () => {
  let now = 1000;
  const signal = new AbortController().signal;
  const queue = [
    { timestamp: 1000, buses: [{ time: 1000 }] },
    { timestamp: 999, buses: [] },
    { timestamp: 900, buses: [] },
    { timestamp: 1105, buses: [] },
  ];
  const feed = createFeed(
    "buses",
    async () => queue.shift(),
    () => now * 1000,
  );
  await feed.poll(signal);
  for (now of [1015, 1045]) {
    await feed.poll(signal);
    assert.equal(feed.health().status, "degraded");
    assert.equal(feed.read().buses.length, 1);
  }
  now = 1075;
  await feed.poll(signal);
  assert.equal(queue.length, 1);
  assert.equal(feed.health().nextPollAt, 1105);
  now = 1105;
  await feed.poll(signal);
  assert.equal(feed.health().status, "ok");
  assert.deepEqual(feed.read().buses, []);
});
test("no overlapping requests or late writes after shutdown", async () => {
  const controller = new AbortController();
  const pending = Promise.withResolvers();
  let calls = 0;
  const gps = createFeed(
    "buses",
    async (signal) => {
      assert.equal(signal, controller.signal);
      calls++;
      return pending.promise;
    },
    () => 1000000,
  );
  const running = gps.run(controller.signal);
  await gps.poll(controller.signal);
  controller.abort();
  pending.resolve({ timestamp: 1000, buses: [] });
  await running;
  assert.equal(calls, 1);
  assert.equal(gps.read(), null);
});
test(
  "shutdown interrupts a sleeping collector",
  { timeout: 1000 },
  async () => {
    const controller = new AbortController();
    const gps = createFeed(
      "buses",
      async () => ({ timestamp: 1000, buses: [] }),
      () => 1000000,
    );
    const running = gps.run(controller.signal);
    await new Promise((resolve) => setImmediate(resolve));
    assert.equal(gps.health().status, "ok");
    controller.abort();
    await running;
  },
);

test("a Redis failure preserves fresh local state and retries on normal GPS cadence", async () => {
  let now = 1000;
  const signal = new AbortController().signal;
  const feed = createFeed(
    "buses",
    async () => ({ timestamp: now, buses: [] }),
    () => now * 1000,
    async (key, snapshot) => {
      assert.equal(key, "buses");
      assert.equal(snapshot.timestamp, now);
      if (now === 1000) throw Error("cache down");
      return true;
    },
  );
  await feed.poll(signal);
  assert.equal(feed.health().redis, "unavailable");
  assert.equal(feed.health().failures, 0);
  assert.equal(feed.read().timestamp, 1000);
  now += 15;
  await feed.poll(signal);
  assert.equal(feed.health().redis, "published");
  assert.equal(feed.read().timestamp, 1015);
});
