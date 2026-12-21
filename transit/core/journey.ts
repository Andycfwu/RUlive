import {
  separation,
  type Anchor,
  type Fix,
  type Walk,
  type WalkRouter,
} from "./walking.ts";
import type { Run, Call, Service } from "./timetable.ts";

export const boardingBuffer = 60,
  transferBuffer = 120,
  horizon = 3 * 3600;
const maxApproach = 15 * 60;
export type Approach = { seconds: number; walk?: Walk };
export type Endpoint = { stop?: number; anchor?: Anchor | Fix };
export type Access = Map<number, Approach>;
export type Connections = {
  inbound: Access;
  outbound: Access;
  direct?: Approach;
  nearbyGap?: boolean;
};
export type Leg = { run: Run; from: Call; to: Call };
export type Plan = {
  before: Approach;
  after: Approach;
  legs: Leg[];
  leave: number;
  arrive: number;
};
export type Departure = {
  run: Run;
  call: Call;
  access: Approach;
  slack: number;
};
export type CatchOption = { next: Departure; feasible?: Departure };
const zero = { seconds: 0 };
function approach(walk: Walk): Approach {
  // Unmapped gaps aren't route geometry. Reserve one second per metre as
  // additional time for a rider to find the path or platform.
  return { seconds: walk.seconds + walk.startGap + walk.endGap, walk };
}
export function connect(
  router: WalkRouter | undefined,
  platforms: (Anchor | undefined)[],
  origin: Endpoint,
  target?: Endpoint,
): Connections {
  let direct: Approach | undefined;
  const anchors = platforms.filter((a): a is Anchor => !!a);
  const end = target?.anchor;
  const goal = end && !("accuracy" in end) ? end : undefined;
  const search = (input: Endpoint, reverse: boolean) => {
    const access: Access = new Map();
    if (input.stop !== undefined) access.set(input.stop, zero);
    if (!router || !input.anchor) return access;
    const start = input.anchor;
    const other = "accuracy" in start ? undefined : start.alternate;
    const goals =
      reverse || !goal ? [] : goal.alternate ? [goal, goal.alternate] : [goal];
    // An alternate is a separate mapped path near the building. Try the
    // original point for local walks first. Never link the two components.
    for (const point of other ? [start, other] : [start]) {
      const targets = direct ? [] : goals;
      const stops = other && point === start ? [] : anchors;
      if (!stops.length && !targets.length) continue;
      const paths = router.paths(
        point,
        [...stops, ...targets],
        reverse,
        targets.length ? 3600 : maxApproach,
      );
      for (const candidate of targets) {
        const path = paths.get(candidate.node);
        if (path) {
          direct = approach({
            ...path,
            endGap: Math.ceil(candidate.gap),
            alternateStart: point !== start,
            alternateEnd: candidate !== goal,
          });
          break;
        }
      }
      if (!stops.length) continue;
      platforms.forEach((platform, stop) => {
        if (!platform || input.stop === stop) return;
        const path = paths.get(platform.node);
        if (!path) return;
        // Shared nodes can have different unmapped distances at each endpoint.
        const gap = Math.ceil(platform.gap);
        const link = approach({
          ...path,
          ...(reverse
            ? { startGap: gap, alternateEnd: point !== start }
            : { endGap: gap, alternateStart: point !== start }),
        });
        if (link.seconds <= maxApproach) access.set(stop, link);
      });
    }
    return access;
  };
  const inbound = search(origin, false),
    outbound = target ? search(target, true) : new Map<number, Approach>();
  // A long ride between nearby campuses can reflect a break in the map.
  // Use proximity only to explain coverage, never to invent a walk or ETA.
  const nearbyGap =
    !direct &&
    !!origin.anchor &&
    !!goal &&
    separation(origin.anchor.point, goal.point) <= 1000;
  return { inbound, outbound, direct, nearbyGap };
}

function canExit(run: Run, from: Call, to: Call) {
  return (
    to.order > from.order &&
    to.stop !== from.stop &&
    to.drop &&
    to.arrival > from.board &&
    !run.calls
      .slice(from.order + 1, to.order)
      .some(
        (call) =>
          call.basis === "predicted" &&
          (call.arrival < from.board || call.arrival > to.arrival),
      )
  );
}
export function departures(
  service: Service,
  inbound: Access,
  now: number,
  route?: string,
  selected?: number,
) {
  const choices = new Map<string, Departure[]>();
  for (const run of service.runs) {
    if (route && run.route !== route) continue;
    for (const call of run.calls) {
      const access = inbound.get(call.stop);
      if (
        !access ||
        !call.pickup ||
        call.board <= now ||
        call.board > now + horizon ||
        !run.calls.some((c) => canExit(run, call, c))
      )
        continue;
      const key = run.route + "/" + call.stop;
      if (!choices.has(key)) choices.set(key, []);
      choices
        .get(key)!
        .push({ run, call, access, slack: call.board - now - access.seconds });
    }
  }
  const result: CatchOption[] = [];
  for (const items of choices.values()) {
    items.sort((a, b) => a.call.board - b.call.board);
    result.push({
      next: items[0],
      feasible: items.find((d) => d.slack >= boardingBuffer),
    });
  }
  return result.sort(
    (a, b) =>
      Number(b.next.call.stop === selected) -
        Number(a.next.call.stop === selected) ||
      (a.feasible?.call.board ?? Infinity) -
        (b.feasible?.call.board ?? Infinity) ||
      a.next.access.seconds - b.next.access.seconds,
  );
}

const walking = (p: Plan) => p.before.seconds + p.after.seconds;
const signature = (p: Plan) => p.legs.map((l) => l.run.route).join("/");
const key = (p: Plan) =>
  p.legs
    .map((l) => [l.run.id, l.run.date, l.from.order, l.to.order].join(","))
    .join("/");

// Two boarding rounds. The second requires the exact same GTFS stop and a
// two-minute transfer margin. Trip boundaries never imply staying onboard.
export function journeys(
  service: Service,
  paths: Connections,
  start: number,
  end: number,
  arriveBy = false,
) {
  const { inbound, outbound, direct } = paths;
  const rides: Plan[] = [];
  const transfers = new Map<number, Leg[]>();
  const onward: { run: Run; from: Call; to: Call; after: Approach }[] = [];
  let walk: Plan | undefined;
  if (direct && start + direct.seconds <= end) {
    const leave = arriveBy ? end - direct.seconds : start;
    walk = {
      before: direct,
      after: zero,
      legs: [],
      leave,
      arrive: leave + direct.seconds,
    };
  }
  for (const run of service.runs) {
    for (const from of run.calls) {
      if (!from.pickup || from.board < start || from.board > end) continue;
      const before = inbound.get(from.stop);
      const leave = before
        ? from.board - before.seconds - boardingBuffer
        : -Infinity;
      for (let i = from.order + 1; i < run.calls.length; i++) {
        const to = run.calls[i];
        if (to.arrival > end || !canExit(run, from, to)) continue;
        const after = outbound.get(to.stop);
        const leg = { run, from, to };
        if (after && to.arrival + after.seconds <= end) {
          if (before && leave >= start)
            rides.push({
              before,
              after,
              legs: [leg],
              leave,
              arrive: to.arrival + after.seconds,
            });
          onward.push({ ...leg, after });
        }
        if (before && leave >= start && to.arrival + transferBuffer <= end) {
          if (!transfers.has(to.stop)) transfers.set(to.stop, []);
          transfers.get(to.stop)!.push(leg);
        }
      }
    }
  }
  // For a fixed second leg and destination the arrival is fixed. Prefer
  // the latest feasible start for arrive-by, otherwise the shortest access.
  const leaveAt = (l: Leg) =>
    l.from.board - inbound.get(l.from.stop)!.seconds - boardingBuffer;
  for (const list of transfers.values())
    list.sort(
      (a, b) =>
        (arriveBy ? leaveAt(b) - leaveAt(a) : 0) ||
        inbound.get(a.from.stop)!.seconds - inbound.get(b.from.stop)!.seconds ||
        leaveAt(b) - leaveAt(a) ||
        a.to.arrival - b.to.arrival,
    );
  const directRoutes = new Set(rides.map((r) => r.legs[0].run.route));
  for (const { run, from, to, after } of onward) {
    const first = transfers
      .get(from.stop)
      ?.find(
        (l) =>
          l.run !== run &&
          l.from.stop !== to.stop &&
          l.to.arrival + transferBuffer <= from.board,
      );
    if (!first) continue;
    rides.push({
      before: inbound.get(first.from.stop)!,
      after,
      legs: [first, { run, from, to }],
      leave: leaveAt(first),
      arrive: to.arrival + after.seconds,
    });
  }
  const compare = (a: Plan, b: Plan) =>
    (arriveBy ? b.leave - a.leave : a.arrive - b.arrive) ||
    a.legs.length - b.legs.length ||
    walking(a) - walking(b) ||
    a.arrive - b.arrive ||
    b.leave - a.leave;
  rides.sort(compare);
  const alternatives: Plan[] = [];
  const lines = new Set<string>();
  for (const ride of rides) {
    if (lines.has(signature(ride))) continue;
    if (
      alternatives.length &&
      ride.legs.length === 2 &&
      ride.legs[0].run.route === ride.legs[1].run.route &&
      directRoutes.has(ride.legs[0].run.route)
    )
      continue;
    if (
      alternatives.some(
        (p) =>
          (p.legs.length < ride.legs.length ||
            (p.legs.length === 2 && p.arrive < ride.arrive)) &&
          walking(p) <= walking(ride) &&
          p.arrive <= ride.arrive &&
          (!arriveBy || p.leave >= ride.leave),
      )
    )
      continue;
    alternatives.push(ride);
    lines.add(signature(ride));
    if (alternatives.length >= 3) break;
  }
  // A later departure on the same line is useful if there is no competing route.
  if (alternatives.length === 1) {
    const first = alternatives[0];
    const second = rides.find(
      (r) =>
        r.legs.length === first.legs.length &&
        key(r) !== key(first) &&
        r.legs[0].run !== first.legs[0].run &&
        (arriveBy ? r.leave < first.leave : r.leave > first.leave),
    );
    if (second) alternatives.push(second);
  }
  const best =
    walk && (!alternatives.length || compare(walk, alternatives[0]) <= 0)
      ? walk
      : alternatives[0];
  return { walk, rides: alternatives, best };
}
