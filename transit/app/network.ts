import snapshot from "./gtfs.json" with { type: "json" };
import { seasonal } from "../core/season.ts";
import type { Point, Prediction } from "../core/contracts";
export type { Point, Prediction } from "../core/contracts";
export const synthetic = snapshot.sha256 === "synthetic";
export const campuses = [
  "Livingston",
  "Busch",
  "College Ave",
  "Douglass",
  "Cook",
];
export const stops = snapshot.stops.map((s) => ({
  ...s,
  point: s.point as Point,
}));
export const stopArea = (index: number) =>
  campuses[stops[index].campus] ?? "Piscataway";
export const sourceDate = snapshot.retrieved.slice(0, 10);

// Local colors and short descriptions for the TripShot routes.
const display: Record<string, [string, string]> = {
  LX: ["#d40932", "College Ave ↔ Livingston"],
  B: ["#1463d7", "Busch ↔ Livingston"],
  BL: ["#007d77", "Busch ↔ Livingston"],
  REXL: ["#902ac9", "Cook/Douglass ↔ Livingston"],
  A: ["#c75808", "College Ave ↔ Busch"],
  C: ["#38822a", "Busch"],
  EE: ["#a36a00", "College Ave ↔ Cook/Douglass"],
  F: ["#ca2671", "College Ave ↔ Cook/Douglass"],
  H: ["#5950cf", "College Ave ↔ Busch"],
  REXB: ["#662aa6", "Cook/Douglass ↔ Busch"],
  WKND1: ["#007c80", "Weekend 1"],
  WKND2: ["#495ec0", "Weekend 2"],
  "All Campus": ["#45576b", "All Campus"],
  HLX: ["#056797", "HELIX ↔ Busch"],
  Knightsbridge: ["#3658a0", "The Yard ↔ Knightsbridge"],
};
export const routes = snapshot.network.map(
  ({ patterns, calendar, ...info }) => {
    const [color, title] = seasonal(info.id)
      ? [
          display[info.id.endsWith("2") ? "WKND2" : "WKND1"][0],
          info.name || info.id,
        ]
      : display[info.id];
    const ids = [...new Set(patterns.flatMap((p) => p.ids))];
    return {
      ...info,
      shuttle: ["HLX", "Knightsbridge"].includes(info.id),
      ids,
      color,
      title,
      patterns,
      windowOn(day: number): number[] | undefined {
        return calendar.windows[calendar.slots[day - calendar.start]];
      },
    };
  },
);
export type Route = (typeof routes)[number];
const eastern = new Intl.DateTimeFormat("sv-SE", {
  timeZone: "America/New_York",
  year: "numeric",
  month: "2-digit",
  day: "2-digit",
  hour: "2-digit",
  minute: "2-digit",
  hourCycle: "h23",
});
// Pick the day's network, not a claim that each route currently has a bus.
// Include overnight runs from the previous service date until their last stop.
export function serviceRoutes(now: Date, includeShuttles = false) {
  const [date, clock] = eastern.format(now).split(" ");
  const day = Date.parse(date) / 86400000;
  const [h, m] = clock.split(":").map(Number);
  const sec = h * 3600 + m * 60;
  const core = routes.filter((r) => includeShuttles || !r.shuttle);
  const overnight = core.filter(
    (r) => (r.windowOn(day - 1)?.[1] ?? -1) >= 86400 + sec,
  );
  const today = core.filter((r) => r.windowOn(day));
  if (overnight.length)
    return [
      ...new Set([
        ...overnight,
        ...today.filter((r) => r.windowOn(day)![0] <= sec),
      ]),
    ];
  const current = today.filter(
    (r) => r.windowOn(day)![1] >= sec && r.windowOn(day)![0] <= sec,
  );
  // On transition days GTFS can put the outgoing overnight service and
  // tomorrow's 24:00 departures alongside the daytime break routes.
  if (current.length && (sec < 21600 || today.some((r) => seasonal(r.id))))
    return current;
  return today.filter((r) => {
    const [start, end] = r.windowOn(day)!;
    return start < 86400 && end >= 21600;
  });
}
export const localRoutes = (campus: number, network: Route[] = routes) =>
  network.filter((r) => r.ids.some((i) => stops[i].campus === campus));
export function distance(a: Point, b: Point) {
  return Math.hypot((a[0] - b[0]) * 84500, (a[1] - b[1]) * 111100);
}
export function nearest(p: Point, ids = stops.map((_, i) => i)) {
  return ids.reduce((a, b) =>
    distance(p, stops[a].point) <= distance(p, stops[b].point) ? a : b,
  );
}
export function eta(at: number, now: number) {
  const seconds = at - now;
  if (seconds <= 0) return "";
  return seconds < 60 ? "Due" : Math.floor(seconds / 60) + " min";
}
export function arrivals(
  list: Route[],
  stop: number,
  predictions: Prediction[],
  now: number,
) {
  return predictions
    .flatMap((p) => {
      if (p.stop !== stops[stop].id || p.at <= now) return [];
      const route = list.find((r) => r.id === p.route);
      if (!route?.ids.includes(stop)) return [];
      const ends = route.title.split(" ↔ ");
      const dest =
        route.id === "Knightsbridge"
          ? p.stop === "27767"
            ? ends[1]
            : ends[0]
          : ends.find((e) => !e.includes(stopArea(stop))) || ends[0];
      return [{ prediction: p, route, dest, eta: eta(p.at, now) }];
    })
    .sort((a, b) => a.prediction.at - b.prediction.at);
}

export const nearbyLimit = 1000;
export function locationIssue(point: Point, accuracy: number) {
  if (
    !point.every(Number.isFinite) ||
    !Number.isFinite(accuracy) ||
    accuracy < 0 ||
    accuracy > 150
  )
    return "Location is approximate. Choose a campus or wait for GPS.";
  if (distance(point, stops[nearest(point)].point) > nearbyLimit)
    return "Outside the service area. Choose a campus.";
  return null;
}

// Estimate the transit area from the nearest stop. Keep a stable selection
// when two stops are closer than the accuracy of the current fix.
export function locateStop(
  point: Point,
  accuracy: number,
  network: Route[],
  previous?: number,
) {
  if (locationIssue(point, accuracy)) return null;
  const closest = nearest(point);
  const margin = Math.min(45, Math.max(12, accuracy));
  const last = previous === undefined ? undefined : stops[previous];
  const area =
    last &&
    distance(point, last.point) <=
      distance(point, stops[closest].point) + margin
      ? last.campus
      : stops[closest].campus;
  const candidates = stops.flatMap((s, i) =>
    s.campus === area && network.some((r) => r.ids.includes(i)) ? [i] : [],
  );
  const best = nearest(
    point,
    candidates.length
      ? candidates
      : stops.flatMap((s, i) => (s.campus === area ? [i] : [])),
  );
  if (
    previous !== undefined &&
    candidates.includes(previous) &&
    distance(point, stops[previous].point) <=
      distance(point, stops[best].point) + margin
  )
    return previous;
  return best;
}
export function boardingStop(
  point: Point,
  campus: number,
  route: Route,
  previous?: number,
  accuracy = 0,
) {
  const choices = route.ids.filter((i) => stops[i].campus === campus);
  const best = nearest(point, choices.length ? choices : route.ids);
  if (
    previous !== undefined &&
    choices.includes(previous) &&
    distance(point, stops[previous].point) <=
      distance(point, stops[best].point) + Math.min(45, Math.max(12, accuracy))
  )
    return previous;
  return best;
}
export function nearbyStops(point: Point, network: Route[]) {
  return stops
    .map((s, i) => ({
      i,
      meters: distance(point, s.point),
      lines: network.filter((r) => r.ids.includes(i)),
    }))
    .sort((a, b) => a.meters - b.meters);
}
export function distanceLabel(meters: number) {
  if (meters < 10) return "<10 m";
  return meters < 1000
    ? Math.round(meters / 10) * 10 + " m"
    : (meters / 1000).toFixed(1) + " km";
}
