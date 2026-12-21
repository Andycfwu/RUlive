import type { Disruption } from "./contracts.ts";
import type { PlanningFeed } from "./planningFeed.ts";
import { dayCode, eastern, serviceStart } from "./campusTime.ts";

type RouteInfo = { id: string; patterns: { ids: number[] }[] };
type Spec = [
  id: string,
  route: number,
  pattern: number,
  calendar: number,
  times: number[],
];
export type TableData = {
  schema: 1;
  version: string;
  days: number[][];
  runs: Spec[];
};
export type Basis = "predicted" | "scheduled" | "estimated";
export type Call = {
  stop: number;
  order: number;
  arrival: number;
  board: number;
  pickup: boolean;
  drop: boolean;
  basis: Basis;
};
export type Run = {
  id: string;
  date: string;
  route: string;
  pattern: number;
  calls: Call[];
};
export type Change = Disruption & {
  date: string;
  when: number;
  stops: number[];
};
export type Service = {
  runs: Run[];
  changes: Change[];
  fresh: boolean;
  covered: boolean;
};

type Update = {
  stop: number;
  sequence: number;
  at: number;
  time: number;
  date: string | null;
};
type Info = { updates: Update[]; notices: Disruption[] };
export const observationLifetime = 90;
export function freshSample(time: number, now: number) {
  return (
    Number.isFinite(time) &&
    time > now - observationLifetime &&
    time <= now + 15
  );
}

// An individual GPS-based estimate or skipped call can be older than
// the enclosing feed. Retire each observation even if the next read fails.
export function nextExpiry(feed: PlanningFeed, now: number) {
  if (!freshSample(feed.timestamp, now)) return;
  let expiry = feed.timestamp + observationLifetime;
  const consider = (time: number) => {
    if (freshSample(time, now))
      expiry = Math.min(expiry, time + observationLifetime);
  };
  for (const n of feed.notices) consider(n.time);
  for (const [, , calls] of feed.updates)
    for (let i = 3; i < calls.length; i += 4) consider(calls[i]);
  return expiry;
}
function byTrip(feed: PlanningFeed, now: number) {
  const byId = new Map<string, Info>();
  function entry(id: string) {
    if (!byId.has(id)) byId.set(id, { updates: [], notices: [] });
    return byId.get(id)!;
  }
  for (const n of feed.notices)
    if (freshSample(n.time, now)) entry(n.trip).notices.push(n);
  for (const [id, date, calls] of feed.updates) {
    const group = entry(id);
    for (let i = 0; i < calls.length; i += 4) {
      const stop = calls[i],
        sequence = calls[i + 1],
        at = calls[i + 2],
        time = calls[i + 3];
      if (
        !freshSample(time, now) ||
        !Number.isSafeInteger(at) ||
        at <= now ||
        at > now + 5400
      )
        continue;
      group.updates.push({ stop, sequence, at, time, date });
    }
  }
  return byId;
}

// Decode once, group by service rather than expanding every trip for every day.
export class Timetable {
  readonly version: string;
  private readonly routes: RouteInfo[];
  private readonly stops: { id: string }[];
  private readonly services = new Map<number, Spec[][]>();
  private first = Infinity;
  private last = -Infinity;
  constructor(
    data: TableData,
    version: string,
    routes: RouteInfo[],
    stops: { id: string }[],
  ) {
    if (
      data.schema !== 1 ||
      data.version !== version ||
      !data.runs.length ||
      !data.days.length
    )
      throw Error("Mismatched timetable");
    this.version = version;
    this.stops = stops;
    this.routes = routes;
    const groups: Spec[][] = data.days.map(() => []);
    const seen = new Set<string>();
    for (const spec of data.runs) {
      const [id, route, pattern, service, times] = spec;
      const ids = routes[route]?.patterns[pattern]?.ids;
      if (
        !id ||
        seen.has(id) ||
        !ids ||
        !groups[service] ||
        times.length !== 4 * ids.length ||
        !times.every(Number.isSafeInteger)
      )
        throw Error("Invalid scheduled trip");
      seen.add(id);
      let prev = -1,
        last = 0;
      for (let i = 0; i < times.length; i += 4) {
        const seq = times[i],
          a = times[i + 1],
          d = times[i + 2],
          flags = times[i + 3];
        if (
          !stops[ids[i / 4]] ||
          seq <= prev ||
          a < last ||
          a > d ||
          d >= 172800 ||
          flags < 0 ||
          flags > 3
        )
          throw Error("Invalid stop call");
        prev = seq;
        last = d;
      }
      groups[service].push(spec);
    }
    data.days.forEach((days, i) => {
      let prev = -Infinity;
      for (const d of days) {
        if (!Number.isInteger(d) || d <= prev || d < 18000 || d > 50000)
          throw Error("Invalid calendar");
        prev = d;
        if (!groups[i].length) continue;
        if (!this.services.has(d)) this.services.set(d, []);
        this.services.get(d)!.push(groups[i]);
        this.first = Math.min(this.first, d);
        this.last = Math.max(this.last, d);
      }
    });
    if (!this.services.size) throw Error("No scheduled dates");
  }

  service(
    start: number,
    end: number,
    now: number,
    feed?: PlanningFeed,
  ): Service {
    if (
      ![start, end, now].every(Number.isFinite) ||
      end < start ||
      end - start > 86400
    )
      throw Error("Invalid planning window");
    const fresh =
      !!feed &&
      feed.version === this.version &&
      freshSample(feed.timestamp, now);
    const info = fresh ? byTrip(feed!, now) : new Map<string, Info>();
    const first = eastern(start).day,
      last = eastern(end).day;
    const runs: Run[] = [],
      changes: Change[] = [];
    for (let day = first - 2; day <= last + 1; day++) {
      const groups = this.services.get(day);
      if (!groups) continue;
      const base = serviceStart(day),
        date = dayCode(day);
      for (const group of groups)
        for (const [id, ri, pattern, , times] of group) {
          const detail = info.get(id);
          const begin = base + times[1],
            finish = base + times.at(-2)!;
          const allowance = detail ? 5400 : 0;
          if (begin > end + allowance || finish < start - allowance) continue;
          const { id: route, patterns } = this.routes[ri];
          const ids = patterns[pattern].ids;
          const skipped = new Set<number>();
          let canceled = false;
          for (const n of detail?.notices ?? []) {
            if (n.route !== route || n.pattern !== pattern) continue;
            if (
              n.serviceDate
                ? n.serviceDate !== date
                : begin > now + 5400 || finish < now - 5400
            )
              continue;
            if (n.kind === "canceled") {
              canceled = true;
              if (begin <= end && finish >= start)
                changes.push({ ...n, date, when: begin, stops: ids });
            } else if (n.kind === "skipped") {
              // Suppress ambiguous visits to the same platform conservatively.
              for (const [k, index] of ids.entries()) {
                if (
                  this.stops[index].id !== n.stop ||
                  (n.sequence != null && n.sequence !== times[k * 4])
                )
                  continue;
                skipped.add(k);
                const when = base + times[4 * k + 1];
                if (when >= start && when <= end)
                  changes.push({ ...n, date, when, stops: [index] });
              }
            }
          }
          if (canceled) continue;
          const predictions = new Map<number, Update>();
          for (const u of detail?.updates ?? []) {
            if (u.date && u.date !== date) continue;
            const k =
              u.sequence === -1
                ? ids.indexOf(u.stop)
                : ids.findIndex(
                    (stop, i) => stop === u.stop && times[4 * i] === u.sequence,
                  );
            if (
              k < 0 ||
              skipped.has(k) ||
              (u.sequence === -1 && ids.lastIndexOf(u.stop) !== k)
            )
              continue;
            if (Math.abs(u.at - base - times[4 * k + 1]) > 5400) continue;
            if ((predictions.get(k)?.time ?? -1) < u.time)
              predictions.set(k, u);
          }
          // Prediction times are arrivals. Use them as conservative boarding
          // deadlines. An unreported downstream arrival can inherit a delay,
          // never a later boarding deadline or a new prediction label.
          let delay = 0;
          const calls: Call[] = ids.map((stop, order) => {
            const offset = order * 4,
              flags = times[offset + 3];
            const scheduled = base + times[offset + 1];
            const forecast = predictions.get(order);
            if (forecast) delay = Math.max(0, forecast.at - scheduled);
            return {
              stop,
              order,
              arrival: forecast?.at ?? scheduled + delay,
              board: forecast?.at ?? base + times[offset + 2],
              pickup: !!(flags & 1) && !skipped.has(order),
              drop: !!(flags & 2) && !skipped.has(order),
              basis: forecast ? "predicted" : delay ? "estimated" : "scheduled",
            };
          });
          if (calls.some((c) => c.board >= start && c.board <= end && c.pickup))
            runs.push({ id, date, route, pattern, calls });
        }
    }
    return {
      runs,
      changes,
      fresh,
      covered: (first <= this.last && last >= this.first) || runs.length > 0,
    };
  }
}
