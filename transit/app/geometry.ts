import { decode } from "@googlemaps/polyline-codec/dist/index.esm.js";
import encoded from "./geometry.json" with { type: "json" };
import type { Point } from "./network";

// Keep inactive variants encoded. Stable array identity also preserves
// the per-shape distance cache used by marker motion.
const cache = new Map<number, Point[]>();
export function pathFor(index: number): Point[] {
  const hit = cache.get(index);
  if (hit) return hit;
  const points = decode(encoded[index], 5).map(([lat, lon]): Point => [
    lon,
    lat,
  ]);
  cache.set(index, points);
  return points;
}
