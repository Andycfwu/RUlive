// Persistent identifiers only. Graph node numbers, location fixes, feed
// snapshots and unreviewed calendar entries never belong in preferences.
export type Pair = { from: string; to: string };
export type Lesson = Pair & {
  id: string;
  name: string;
  days: number[];
  minute: number;
  start: number;
  end: number;
  skip: number[];
  remind: boolean;
};
export type Preferences = {
  schema: 1;
  stars: string[];
  trips: Pair[];
  classes: Lesson[];
  changes: boolean;
  notify: boolean;
};
export const blank: Preferences = {
  schema: 1,
  stars: [],
  trips: [],
  classes: [],
  changes: false,
  notify: false,
};
const placeKey = (s: unknown): s is string =>
  typeof s === "string" && /^(?:b:[0-9]+|s:[a-zA-Z0-9-]{1,80})$/.test(s);
const starKey = (s: unknown): s is string =>
  placeKey(s) || (typeof s === "string" && /^r:[A-Za-z0-9 ]{1,45}$/.test(s));
const day = (n: number) => Number.isInteger(n) && n >= 18000 && n <= 50000;
export function validPair(p: Pair) {
  return (
    !!p &&
    (p.from === "here" || placeKey(p.from)) &&
    placeKey(p.to) &&
    p.from !== p.to
  );
}
export const sameTrip = (a: Pair, b: Pair) =>
  a.from === b.from && a.to === b.to;
export function validLesson(p: Lesson) {
  return (
    validPair(p) &&
    typeof p.id === "string" &&
    /^[a-zA-Z0-9-]{1,80}$/.test(p.id) &&
    typeof p.name === "string" &&
    !!p.name.trim() &&
    p.name.length <= 80 &&
    Array.isArray(p.days) &&
    p.days.length > 0 &&
    p.days.length <= 7 &&
    new Set(p.days).size === p.days.length &&
    p.days.every((x) => Number.isInteger(x) && x >= 0 && x < 7) &&
    Number.isInteger(p.minute) &&
    p.minute >= 0 &&
    p.minute <= 1439 &&
    day(p.start) &&
    day(p.end) &&
    p.start <= p.end &&
    p.end - p.start <= 730 &&
    Array.isArray(p.skip) &&
    p.skip.length <= 120 &&
    p.skip.every(day) &&
    typeof p.remind === "boolean"
  );
}
export function readPreferences(text: string | null): Preferences {
  if (!text || text.length > 512000) return blank;
  try {
    const value = JSON.parse(text);
    if (value?.schema !== 1) return blank;
    const stars: string[] = Array.isArray(value.stars)
      ? value.stars.filter(starKey)
      : [];
    const trips: Pair[] = [];
    for (const x of Array.isArray(value.trips) ? value.trips : []) {
      if (validPair(x) && !trips.some((t) => sameTrip(x, t)))
        trips.push({ from: x.from, to: x.to });
      if (trips.length >= 100) break;
    }
    const classes: Lesson[] = [];
    for (const x of Array.isArray(value.classes) ? value.classes : []) {
      if (!validLesson(x) || classes.some((c) => c.id === x.id)) continue;
      const { id, from, to, name, days, minute, start, end, skip, remind } = x;
      classes.push({
        id,
        from,
        to,
        name,
        days,
        minute,
        start,
        end,
        skip,
        remind,
      });
      if (classes.length >= 100) break;
    }
    return {
      schema: 1,
      stars: [...new Set(stars)].slice(0, 750),
      trips,
      classes,
      changes: value.changes === true,
      notify: value.notify === true,
    };
  } catch {
    return blank;
  }
}
