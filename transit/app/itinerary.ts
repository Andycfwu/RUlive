import { alignShape, section, type Cut } from "../core/directions";
import {
  dateText,
  eastern,
  localInstant,
  parseMinute,
  timeText,
} from "../core/campusTime";
import { horizon, type Plan, type Leg } from "../core/journey";
import type { Request, Preview } from "./places";
import { routes, stops, type Point } from "./network";
import { pathFor } from "./geometry";
export const routeOf = (id: string) => routes.find((r) => r.id === id)!;
export function timing(at: number, mode: "depart" | "arrive") {
  const { day, minute } = eastern(at);
  return { mode, date: dateText(day), time: timeText(minute) };
}
export function interval(now: number, when?: Request["timing"]) {
  if (!when) return { start: now, end: now + horizon, arriveBy: false };
  const day = Date.parse(when.date) / 86400000,
    minute = parseMinute(when.time);
  if (
    !Number.isInteger(day) ||
    minute === undefined ||
    day < 18000 ||
    day > 50000 ||
    dateText(day) !== when.date
  )
    return;
  const at = localInstant(day, minute);
  if (!at || at < now - 59) return;
  const arriveBy = when.mode === "arrive";
  if (arriveBy && at <= now) return;
  const start = arriveBy ? Math.max(now, at - horizon) : Math.max(at, now);
  return { start, end: arriveBy ? at : start + horizon, arriveBy };
}

const aligned = new Map<string, { line: Point[]; cuts: Cut[] | undefined }>();
export function ridePath({ run, from, to }: Leg) {
  const route = routeOf(run.route);
  const key = route.id + "/" + run.pattern;
  if (!aligned.has(key)) {
    const variant = route.patterns[run.pattern],
      line = pathFor(variant.path);
    aligned.set(key, {
      line,
      cuts: alignShape(
        line,
        variant.ids.map((i) => stops[i].point),
      ),
    });
  }
  const { line, cuts } = aligned.get(key)!;
  if (!cuts) return;
  const a = cuts[from.order],
    b = cuts[to.order];
  return {
    path: section(line, a, b),
    color: route.color,
    startGap: a.gap,
    endGap: b.gap,
  };
}
export function routePreview(
  plan: Plan,
  title: string,
  detail: string,
): Preview | undefined {
  const legs: Preview["legs"] = [];
  if (plan.before.walk) legs.push({ path: plan.before.walk.points });
  for (const leg of plan.legs) {
    const piece = ridePath(leg);
    if (!piece) return;
    legs.push(piece);
  }
  if (plan.after.walk) legs.push({ path: plan.after.walk.points });
  if (!legs.some((l) => l.path.length > 1)) return;
  const second = plan.legs[1];
  if (!second) return { title, detail, legs };
  const stop = stops[second.from.stop];
  const route = routeOf(second.run.route);
  // The recorded transfer stop can differ from the nearest point on the
  // route shape. Do not draw a connecting path across the gap.
  return {
    title,
    detail: "Change at " + stop.name,
    legs,
    change: {
      point: stop.point,
      name: stop.name,
      route: route.id,
      color: route.color,
    },
  };
}
