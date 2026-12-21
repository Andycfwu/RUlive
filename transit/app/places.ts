import { useEffect, useState } from "react";
import type { Point } from "../core/contracts";
import type { Anchor, Building, Fix, Walk, WalkRouter } from "../core/walking";
import { campuses, stopArea, stops } from "./network";

export type Request = {
  from: string;
  to: string;
  catchAt?: { stop: number; route?: string };
  timing?: { mode: "depart" | "arrive"; date: string; time: string };
};
export type Preview = {
  title: string;
  detail: string;
  legs: { path: Point[]; color?: string }[];
};
export type Place = {
  id: string;
  name: string;
  area: string;
  number?: string;
  stop?: number;
  anchor?: Anchor;
  building?: Building;
};

export function places(router?: WalkRouter): Place[] {
  const list: Place[] = stops.map((s, i) => ({
    id: "s:" + s.id,
    name: s.name,
    area: stopArea(i),
    stop: i,
    anchor: router?.platform(s),
  }));
  for (const b of router?.data.buildings ?? []) {
    list.push({
      id: b.id,
      name: b.name,
      number: b.number,
      area: campuses[b.campus],
      anchor: b,
      building: b,
    });
  }
  return list;
}
const aliases: Record<string, string> = {
  "Rutgers Business School": "rbs",
  "Livingston Student Center": "lsc",
  "Busch Student Center": "bsc",
  "College Avenue Student Center": "casc",
  "Allison Road Classroom Building": "arc",
  "Hill Center Bldg For The Mathematical Sciences": "hill center",
  "Livingston Student Housing Building A": "livingston apartments a",
};
const normalize = (s: string) =>
  s
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, " ")
    .trim();
export function searchPlaces(items: Place[], query: string) {
  const term = normalize(query);
  const score = (p: Place) => {
    const name = normalize(p.name);
    if (
      term === name ||
      (p.number && term === p.number) ||
      term === aliases[p.name]
    )
      return 0;
    if (name.startsWith(term)) return 1;
    if (name.includes(term)) return 2;
    const words = normalize(
      [name, p.area, p.number, aliases[p.name]].join(" "),
    );
    return term.split(" ").every((word) => words.includes(word)) ? 3 : 4;
  };
  return items
    .map((p) => ({ p, score: score(p) }))
    .filter((x) => x.score < 4)
    .sort((a, b) => a.score - b.score)
    .map((x) => x.p);
}

let cached: Promise<WalkRouter> | undefined;
function load() {
  cached ??= Promise.all([
    import("../core/walking"),
    fetch("/walking-v1.json", { signal: AbortSignal.timeout(15000) }).then(
      (r) => {
        if (!r.ok) throw Error("Walking data unavailable");
        return r.json();
      },
    ),
  ])
    .then(([{ WalkRouter }, data]) => new WalkRouter(data))
    .catch((error) => {
      cached = undefined;
      throw error;
    });
  return cached;
}
export function useWalking(enabled: boolean) {
  const [router, setRouter] = useState<WalkRouter>();
  const [failed, setFailed] = useState(false);
  const [attempt, retry] = useState(0);
  useEffect(() => {
    if (!enabled || router) return;
    let active = true;
    setFailed(false);
    load().then(
      (r) => {
        if (active) setRouter(r);
      },
      () => {
        if (active) setFailed(true);
      },
    );
    return () => {
      active = false;
    };
  }, [enabled, router, attempt]);
  return { router, failed, retry: () => retry((i) => i + 1) };
}

export function walkingTime(seconds: number) {
  return seconds < 60 ? "<1 min" : Math.ceil(seconds / 60) + " min";
}
export function walkDetails(path: Walk) {
  return [
    Math.round(path.metres) + " m",
    path.steps ? "Steps" : null,
    path.crossings
      ? path.crossings + (path.crossings === 1 ? " crossing" : " crossings")
      : null,
  ]
    .filter(Boolean)
    .join(" · ");
}
export function originFor(request: Request, items: Place[], fix: Fix | null) {
  return request.from === "here"
    ? (fix ?? undefined)
    : items.find((p) => p.id === request.from)?.anchor;
}
