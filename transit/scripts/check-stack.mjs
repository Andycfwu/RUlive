// Readiness and edge checks for the isolated synthetic deployment.
import assert from "node:assert/strict";
import { demoOrigin } from "./demo-origin.mjs";
const origin = demoOrigin();
async function request(path, code = 200, init = {}) {
  const response = await fetch(origin + path, {
    redirect: "manual",
    signal: AbortSignal.timeout(5000),
    ...init,
  });
  assert.equal(response.status, code, path);
  return response;
}
const gps = await (await request("/api/vehicles")).json();
assert.equal(gps.version, "synthetic", "Refusing to test a non-demo service");
assert.equal(gps.buses.length, 30);
assert.ok(gps.buses.every((b) => b.id.startsWith("synthetic-")));
for (const path of [
  "/metrics",
  "/health",
  "/v1/snapshot",
  "/.gtfs/trips.json",
  "/.env",
  "/api/internal",
])
  await request(path, 404);
await request("/", 405, { method: "POST" });
const home = await request("/");
assert.match(home.headers.get("permissions-policy"), /geolocation=\(self\)/);
assert.match(await home.text(), /DEMO/);
await request("/api/arrivals", 400);
await request("/api/events?stop=10000&stop=10001", 400);
await request("/api/events?stop=bogus", 400);
const board = await (
  await request("/api/arrivals", 200, {
    headers: { "X-Transit-Stop": "10000" },
  })
).json();
assert.equal(board.version, "synthetic");
assert.equal(board.arrivals.length, 56);
assert.ok(board.arrivals.every((r) => r.stop === "10000"));
const stream = await request("/api/events?stop=10000", 200, {
  signal: AbortSignal.timeout(35000),
});
assert.match(stream.headers.get("content-type"), /text\/event-stream/);
assert.equal(stream.headers.get("content-encoding"), null);
const reader = stream.body.pipeThrough(new TextDecoderStream()).getReader();
let text = "",
  snapshot = false,
  gpsUpdate = false,
  patch = false;
try {
  while (!patch || !gpsUpdate) {
    const { done, value } = await reader.read();
    assert.ok(!done, "Stream ended early");
    text += value;
    let end;
    while ((end = text.indexOf("\n\n")) >= 0) {
      const frame = text.slice(0, end);
      text = text.slice(end + 2);
      const event = frame.match(/^event: (.*)$/m)?.[1];
      if (!event) continue;
      const data = JSON.parse(frame.match(/^data: (.*)$/m)[1]);
      if (event === "snapshot") {
        assert.equal(data.version, "synthetic");
        assert.equal(data.arrivals.arrivals.length, 56);
        snapshot = true;
      }
      if (event === "buses") gpsUpdate = data.buses.length === 30;
      if (event === "patch") patch = data.rows.length === 56;
    }
  }
  assert.ok(snapshot);
} finally {
  await reader.cancel();
}
console.log(
  "PASS synthetic web, private endpoints, GPS, scoped ETAs, SSE snapshot and incremental updates",
);
