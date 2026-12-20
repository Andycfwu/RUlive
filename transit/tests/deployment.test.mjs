import test from "node:test";
import assert from "node:assert/strict";
import { limitedBytes } from "../core/limited.ts";
import { readFeed } from "../server/snapshot.mjs";
import { validStop } from "../server/stop.mjs";
import network from "../app/gtfs.json" with { type: "json" };
test("only known stops are accepted including UUID stops", () => {
  for (const { id } of network.stops) assert.ok(validStop(id));
  assert.equal(validStop("10071&stop=10029"), false);
});
test("deployed web fallback cannot poll TripShot, even when shared state is missing", async (t) => {
  const saved = process.env.TRANSIT_SHARED_ONLY;
  process.env.TRANSIT_SHARED_ONLY = "1";
  t.after(() => {
    if (saved === undefined) delete process.env.TRANSIT_SHARED_ONLY;
    else process.env.TRANSIT_SHARED_ONLY = saved;
  });
  t.mock.method(
    globalThis,
    "fetch",
    async () => new Response(null, { status: 503 }),
  );
  let called = false;
  await assert.rejects(
    readFeed("buses", () => {
      called = true;
    }),
    /unavailable/,
  );
  assert.equal(called, false);
  assert.equal(validStop(null), false);
});
test("provider responses are size bounded even with no length header", async () => {
  assert.equal((await limitedBytes(new Response("123"), 3)).length, 3);
  await assert.rejects(limitedBytes(new Response("1234"), 3), /size limit/);
});
