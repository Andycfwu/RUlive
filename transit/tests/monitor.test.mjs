import test from "node:test";
import assert from "node:assert/strict";
import { createMonitor } from "../core/monitor.ts";
import { createFeed } from "../ingestion/feed.ts";

const signal = new AbortController().signal;
test("provider backoff caps, resets, and logs only safe state transitions", async () => {
  let now = 1000,
    calls = 0;
  const logs = [];
  const monitor = createMonitor("worker", (s) => logs.push(JSON.parse(s)));
  const feed = createFeed(
    "buses",
    async () => {
      if (++calls !== 5) throw Error("private-provider-data");
      return { timestamp: now, buses: [] };
    },
    () => now * 1000,
    undefined,
    monitor,
  );
  for (const interval of [30, 60, 120, 120, 15, 30]) {
    await feed.poll(signal);
    assert.equal(feed.health().nextPollAt, now + interval);
    const before = calls;
    now += interval - 1;
    await feed.poll(signal);
    assert.equal(calls, before);
    now++;
  }
  assert.equal(calls, 6);
  assert.deepEqual(
    logs.map((l) => l.event),
    ["unavailable", "recovered", "unavailable"],
  );
  assert.ok(logs[1].outageMs >= 0);
  assert.doesNotMatch(
    JSON.stringify([logs, feed.health()]),
    /private-provider-data/,
  );
});
test("cache repair retries the same fresh snapshot without another provider call", async () => {
  let now = 1000,
    loads = 0;
  const writes = [];
  const feed = createFeed(
    "arrivals",
    async () => {
      loads++;
      return { timestamp: now, arrivals: [] };
    },
    () => now * 1000,
    async (_, data) => {
      writes.push(data.timestamp);
      if (writes.length === 1) throw Error("offline");
      return true;
    },
  );
  await feed.poll(signal);
  assert.equal(feed.health().nextWriteRetryAt, 1005);
  now = 1004;
  await feed.poll(signal);
  assert.deepEqual(writes, [1000]);
  now = 1005;
  await feed.poll(signal);
  assert.equal(feed.health().redis, "published");
  assert.equal(feed.health().nextWriteRetryAt, null);
  assert.deepEqual(writes, [1000, 1000]);
  assert.equal(loads, 1);
});
test("cache repair drops expired snapshots", async () => {
  let now = 1000,
    writes = 0;
  const feed = createFeed(
    "buses",
    async () => ({ timestamp: 913, buses: [] }),
    () => now * 1000,
    async () => {
      writes++;
      throw Error("down");
    },
  );
  await feed.poll(signal);
  now = 1005;
  await feed.poll(signal);
  assert.equal(writes, 1);
  assert.equal(feed.health().nextWriteRetryAt, null);
  assert.equal(feed.health().count, null);
});
