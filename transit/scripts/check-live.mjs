// Read the private deployment through the operator tunnel or Tailscale Serve.
// A quiet stop can have no predictions. Require advancing feed times instead.
import assert from "node:assert/strict";
import { demoOrigin } from "./demo-origin.mjs";
import { applyPatch } from "../core/patch.ts";
import { fresh } from "../core/realtime.ts";

const [, , digest, stop = "10071"] = process.argv;
assert.match(digest ?? "", /^[a-f0-9]{64}$/, "Expected schedule SHA-256");
assert.match(stop, /^\d+$/);
const origin = demoOrigin();
async function read(path, headers = {}, timeout = 8000) {
  const response = await fetch(origin + path, {
    headers,
    signal: AbortSignal.timeout(timeout),
    redirect: "error",
  });
  assert.equal(response.status, 200, path);
  return response;
}

function validate(key, data) {
  assert.ok(fresh(data.timestamp, Date.now() / 1000), key + " feed stale");
  for (const row of data[key]) {
    assert.ok(!row.id?.startsWith("synthetic-"));
    if (key === "arrivals") assert.equal(row.stop, stop);
  }
}

const home = await read("/");
assert.match(home.headers.get("permissions-policy"), /geolocation=\(self\)/);
assert.doesNotMatch(await home.text(), /DEMO/);
for (const key of ["buses", "arrivals"]) {
  const response =
    key === "buses"
      ? await read("/api/vehicles")
      : await read("/api/arrivals", { "X-Transit-Stop": stop });
  const data = await response.json();
  assert.equal(data.version, digest);
  validate(key, data);
}

const stream = await read("/api/events?stop=" + stop, {}, 55000);
assert.match(stream.headers.get("content-type"), /text\/event-stream/);
let buffer = "",
  initial,
  gps,
  board;
for await (const chunk of stream.body.pipeThrough(new TextDecoderStream())) {
  const frames = (buffer + chunk).split("\n\n");
  buffer = frames.pop();
  for (const frame of frames) {
    const event = frame.match(/^event: (.*)$/m)?.[1];
    if (!event || event === "heartbeat") continue;
    const data = JSON.parse(frame.match(/^data: (.*)$/m)[1]);
    if (event === "snapshot") {
      assert.equal(data.version, digest);
      initial = data;
      gps = data.buses;
      board = data.arrivals;
    } else if (event === "buses") gps = data;
    else if (event === "arrivals") board = data;
    else if (event === "patch") board = applyPatch(board, data);
    else assert.fail("Unexpected event " + event);
    validate("buses", gps);
    validate("arrivals", board);
  }
  if (
    initial &&
    gps.timestamp > initial.buses.timestamp &&
    board.timestamp > initial.arrivals.timestamp
  )
    break;
}
assert.ok(
  initial &&
    gps.timestamp > initial.buses.timestamp &&
    board.timestamp > initial.arrivals.timestamp,
  "Both feeds must advance",
);
console.log({
  stop,
  buses: gps.buses.length,
  arrivals: board.arrivals.length,
  gpsTime: gps.timestamp,
  etaTime: board.timestamp,
});
