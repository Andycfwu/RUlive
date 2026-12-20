// Build-time only. Refuse to replace any developer's imported schedule.
import { existsSync, mkdirSync, writeFileSync } from "node:fs";
import { encode } from "@googlemaps/polyline-codec/dist/index.esm.js";
const files = ["app/gtfs.json", "app/geometry.json", ".gtfs/trips.json"];
if (files.some((p) => existsSync(p))) throw Error("Schedule already present");
const stops = Array.from({ length: 27 }, (_, i) => ({
  id: String(10000 + i),
  campus: i % 5,
  name: "Test stop " + (i + 1),
  point: [
    -74.45 + 0.009 * Math.cos((i * Math.PI) / 13),
    40.51 + 0.006 * Math.sin((i * Math.PI) / 13),
  ],
}));
const network = ["LX", "B", "EE", "REXL", "F"].map((id) => ({
  id,
  name: "Test " + id,
  gtfsId: id,
  patterns: [{ path: 0, ids: stops.map((_, i) => i), count: 1 }],
  calendar: {
    start: Math.floor(Date.now() / 86400000) - 1,
    slots: Array(370).fill(0),
    windows: [[0, 86399]],
  },
}));
mkdirSync(".gtfs", { recursive: true });
const data = [
  { sha256: "synthetic", retrieved: new Date().toISOString(), stops, network },
  [
    encode(
      stops.map((s) => [s.point[1], s.point[0]]),
      5,
    ),
  ],
  { fixture: { route: "LX", pattern: 0 } },
];
files.forEach((p, i) =>
  writeFileSync(p, JSON.stringify(data[i]), { flag: "wx" }),
);
