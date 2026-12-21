// Manual observations only. No requests to the TripShot app or feed.
import assert from "node:assert/strict";
import { createInterface } from "node:readline";
import { pathToFileURL } from "node:url";
import { demoOrigin } from "./demo-origin.mjs";

// North-up, untilted Web Mercator in CSS pixels. No operational GPS precision
// should be inferred from the apparent center of a map icon.
export function offset([lon, lat], [cx, cy], zoom) {
  const rad = Math.PI / 180,
    scale = (256 * 2 ** zoom) / (2 * Math.PI);
  const y = (phi) => Math.asinh(Math.tan(phi * rad));
  return [(lon - cx) * rad * scale, (y(cy) - y(lat)) * scale];
}

export function compare(
  samples,
  { at, route, center, zoom, markers = [], etas = [] },
) {
  const t = Date.parse(at) / 1000;
  assert.ok(Number.isFinite(t) && /Z$/.test(at) && route);
  const sample = samples.findLast((s) => s.time <= t && t - s.time <= 6);
  assert.ok(sample, "No preceding sample within 6s");
  const { gps, boards } = sample;
  assert.match(gps.version, /^[a-f0-9]{64}$/);
  const fresh = (stamp) =>
    Number.isFinite(stamp) && stamp <= t + 2 && stamp > t - 90;
  assert.ok(fresh(gps.timestamp), "Stale GPS");
  const buses = gps.buses.filter((b) => b.route === route && fresh(b.time));
  const locations = markers.map(([label, x, y]) => {
    assert.ok(typeof label === "string" && label.length);
    const matches = buses.filter((b) => b.label === label);
    if (matches.length !== 1) return { label, matches: matches.length };
    assert.ok(
      center.length === 2 && [x, y, zoom, ...center].every(Number.isFinite),
    );
    const [px, py] = offset(matches[0].point, center, zoom);
    const pixels = Math.hypot(px - x, py - y);
    const scale =
      (40075016.686 * Math.cos((center[1] * Math.PI) / 180)) /
      (256 * 2 ** zoom);
    return {
      label,
      age: Math.round(t - matches[0].time),
      pixels: +pixels.toFixed(1),
      approxMeters: Math.round(pixels * scale),
    };
  });
  const arrivals = etas.map(([stop, key, minute]) => {
    const board = boards[stop];
    assert.ok(
      board && board.version === gps.version && fresh(board.timestamp),
      "Missing, stale or mismatched board",
    );
    const target = Date.parse(minute) / 1000;
    assert.ok(
      /Z$/.test(minute) &&
        target % 60 === 0 &&
        target >= t - 60 &&
        target < t + 86400,
    );
    assert.ok(typeof key === "string" && key.length);
    const rows = board.arrivals.filter(
      (r) =>
        r.stop === stop &&
        r.route === route &&
        r.at > t &&
        fresh(r.time) &&
        (key.startsWith("#")
          ? r.label === key.slice(1)
          : r.trip.split(":")[0] === key.toLowerCase()),
    );
    // A bus may visit a stop again. Only its first call is its next ETA.
    if (
      !rows.length ||
      (!key.startsWith("#") && rows.length !== 1) ||
      new Set(rows.map((r) => r.id)).size > 1
    )
      return { stop, key, matches: rows.length };
    const actual = Math.min(...rows.map((r) => r.at));
    return {
      stop,
      key,
      age: Math.round(t - board.timestamp),
      minuteDelta: Math.floor((actual - target) / 60),
      secondsFromMinuteStart: actual - target,
    };
  });
  return {
    route,
    skew: +(t - sample.time).toFixed(2),
    fleet: buses.map((b) => b.label),
    locations,
    arrivals,
  };
}

async function run(stops) {
  assert.ok(stops.length <= 6 && stops.every((x) => /^\d+$/.test(x)));
  const origin = demoOrigin(),
    samples = [];
  assert.ok(
    process.stdin.isTTY,
    "Use an interactive terminal for observations",
  );
  const input = createInterface({ input: process.stdin });
  async function read(stop) {
    const r = await fetch(origin + (stop ? "/api/arrivals" : "/api/vehicles"), {
      headers: stop ? { "X-Transit-Stop": stop } : {},
      signal: AbortSignal.timeout(3000),
      redirect: "error",
    });
    assert.ok(r.ok, "HTTP " + r.status);
    return r.json();
  }
  async function tick() {
    const before = Date.now() / 1000;
    while (samples.length && samples[0].time < before - 80) samples.shift();
    try {
      const [gps, ...boards] = await Promise.all([read(), ...stops.map(read)]);
      assert.match(gps.version, /^[a-f0-9]{64}$/);
      const time = Date.now() / 1000;
      assert.ok(
        time - before < 2 && Math.abs(time - gps.now) < 3,
        "Slow capture or clock skew",
      );
      if (!samples.length) console.log("Ready", new Date().toISOString());
      samples.push({
        time,
        gps,
        boards: Object.fromEntries(stops.map((s, i) => [s, boards[i]])),
      });
    } catch (error) {
      console.error(error.message);
    }
  }
  await tick();
  const timer = setInterval(tick, 4000);
  const end = setTimeout(() => input.close(), 240000);
  try {
    for await (const line of input) {
      if (line === "quit") break;
      try {
        console.log(JSON.stringify(compare(samples, JSON.parse(line))));
      } catch (error) {
        console.error(error.message);
      }
    }
  } finally {
    clearInterval(timer);
    clearTimeout(end);
    input.close();
    process.stdin.pause();
  }
}
if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href)
  await run(process.argv.slice(2));

// Fit scale and translation using only fixed stops, never the buses under test.
// Each pair is [RuLive x,y, TripShot x,y] in CSS pixels. Use the pin tip.
export function align(stops, markers, zoom, latitude) {
  assert.ok(
    stops.length >= 3 &&
      markers.length &&
      Number.isInteger(zoom) &&
      Number.isFinite(latitude),
  );
  for (const row of [...stops, ...markers])
    assert.ok(row.length === 4 && row.every(Number.isFinite));
  const mean = stops[0].map(
    (_, i) => stops.reduce((s, r) => s + r[i], 0) / stops.length,
  );
  const [a, b, c, d] = mean;
  let numerator = 0,
    denominator = 0;
  for (const [x, y, u, v] of stops) {
    numerator += (x - a) * (u - c) + (y - b) * (v - d);
    denominator += (x - a) ** 2 + (y - b) ** 2;
  }
  const scale = numerator / denominator;
  assert.ok(Number.isFinite(scale) && scale > 0);
  const error = ([x, y, u, v]) =>
    Math.hypot((x - a) * scale + c - u, (y - b) * scale + d - v);
  const residual = Math.max(...stops.map(error));
  assert.ok(residual <= 2, "Stop anchors disagree");
  const meters =
    (40075016.686 * Math.cos((latitude * Math.PI) / 180)) / (256 * 2 ** zoom);
  return {
    residual,
    distances: markers.map((row) => Math.round(error(row) * meters)),
  };
}
