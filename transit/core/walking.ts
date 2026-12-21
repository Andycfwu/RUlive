import type { Point } from "./contracts.ts";

// Dense node numbers belong to one generated walking index. Only OSM building
// and GTFS stop IDs may be saved between sessions.
export type Anchor = {
  node: number;
  point: Point;
  gap: number;
  alternate?: Anchor;
};
export type Platform = Anchor & { name: string; shared: boolean };
export type Building = Anchor & {
  id: string;
  name: string;
  campus: number;
  number: string;
  entrance: boolean;
};
export type WalkingIndex = {
  schema: 1;
  source: { attribution: string; timestamp: string; reviewOnly?: boolean };
  points: Point[];
  edges: number[];
  stops: Record<string, Platform>;
  buildings: Building[];
};
export type Fix = { point: Point; accuracy: number };
export type Walk = {
  points: Point[];
  segments: number[];
  metres: number;
  seconds: number;
  steps: boolean;
  crossings: number;
  startGap: number;
  endGap: number;
  alternateStart?: boolean;
  alternateEnd?: boolean;
};
type Arc = { to: number; mm: number; ms: number; flags: number };
type Entry = { node: number; cost: number; priority: number };
const walkSpeed = 1.35,
  stairSpeed = 0.75;
const coordinates = (p: Point) =>
  Array.isArray(p) &&
  p.length === 2 &&
  p.every(Number.isFinite) &&
  p[0] > -74.6 &&
  p[0] < -74.35 &&
  p[1] > 40.4 &&
  p[1] < 40.6;
export function separation(a: Point, b: Point) {
  return Math.hypot((a[0] - b[0]) * 84500, (a[1] - b[1]) * 111100);
}
function arc(to: number, mm: number, flags: number): Arc {
  return {
    to,
    mm,
    ms: Math.ceil(mm / (flags & 2 ? stairSpeed : walkSpeed)),
    flags,
  };
}

// Binary min heap. A cheaper label supersedes a queued entry without scanning.
class Frontier {
  entries: Entry[] = [];
  push(e: Entry) {
    const q = this.entries;
    let i = q.length;
    while (i) {
      const parent = (i - 1) >> 1;
      if (q[parent].priority <= e.priority) break;
      q[i] = q[parent];
      i = parent;
    }
    q[i] = e;
  }
  pop() {
    const q = this.entries;
    const first = q[0],
      last = q.pop()!;
    if (q.length) {
      let i = 0;
      while (i * 2 + 1 < q.length) {
        let child = i * 2 + 1;
        if (child + 1 < q.length && q[child + 1].priority < q[child].priority)
          child++;
        if (last.priority <= q[child].priority) break;
        q[i] = q[child];
        i = child;
      }
      q[i] = last;
    }
    return first;
  }
}

export class WalkRouter {
  private readonly forward: Arc[][];
  private readonly backward: Arc[][];
  private readonly scale: number;
  readonly data: WalkingIndex;
  constructor(data: WalkingIndex) {
    this.data = data;
    const { points, edges } = data;
    if (
      data.schema !== 1 ||
      data.source.reviewOnly ||
      !points.length ||
      !points.every(coordinates) ||
      !edges.length ||
      edges.length % 4
    )
      throw Error("Unsupported walking data");
    this.forward = points.map(() => []);
    this.backward = points.map(() => []);
    let scale = Infinity;
    const connect = (a: number, b: number, mm: number, flags: number) => {
      this.forward[a].push(arc(b, mm, flags));
      this.backward[b].push(arc(a, mm, flags));
    };
    // Edges are flat [from, to, mm, flags]. Lengths and time use integer
    // millimetres/milliseconds as in the offline solver.
    for (let i = 0; i < edges.length; i += 4) {
      const a = edges[i],
        b = edges[i + 1],
        mm = edges[i + 2],
        flags = edges[i + 3];
      if (
        !points[a] ||
        !points[b] ||
        !Number.isSafeInteger(mm) ||
        mm <= 0 ||
        !Number.isInteger(flags) ||
        flags < 0 ||
        flags > 7
      )
        throw Error("Invalid walking edge");
      connect(a, b, mm, flags);
      if (flags & 1) connect(b, a, mm, flags);
      const span = separation(points[a], points[b]);
      if (span) scale = Math.min(scale, mm / span);
    }
    this.scale = Number.isFinite(scale) ? (scale * (1 - 1e-10)) / walkSpeed : 0;
    for (const a of [
      ...Object.values(data.stops),
      ...data.buildings.flatMap((b) => (b.alternate ? [b, b.alternate] : [b])),
    ]) {
      if (
        !points[a.node] ||
        !coordinates(a.point) ||
        !Number.isFinite(a.gap) ||
        a.gap < 0 ||
        a.gap > 35 ||
        separation(points[a.node], a.point) > a.gap + 1
      )
        throw Error("Invalid walking endpoint");
    }
  }

  platform(stop: {
    id: string;
    name: string;
    point: Point;
  }): Platform | undefined {
    const match = this.data.stops[stop.id];
    if (
      match &&
      match.name === stop.name &&
      separation(stop.point, match.point) <= 51
    )
      return match;
  }

  // Project a GPS fix onto one segment, retaining the gap as uncertainty.
  // A virtual start can only travel in a direction that the segment permits.
  private locate(fix: Fix) {
    if (
      !coordinates(fix.point) ||
      !Number.isFinite(fix.accuracy) ||
      fix.accuracy < 0 ||
      fix.accuracy > 45
    )
      return;
    const { edges, points } = this.data;
    let nearest: { point: Point; gap: number; exits: Arc[] } | undefined;
    for (let i = 0; i < edges.length; i += 4) {
      const a = edges[i],
        b = edges[i + 1],
        mm = edges[i + 2],
        flags = edges[i + 3];
      if (flags & 4) continue; // Don't start someone in the middle of a crossing.
      const [lon, lat] = points[a],
        x = (points[b][0] - lon) * 84500,
        y = (points[b][1] - lat) * 111100;
      const u = (fix.point[0] - lon) * 84500,
        v = (fix.point[1] - lat) * 111100;
      if (Math.abs(u) > Math.abs(x) + 35 || Math.abs(v) > Math.abs(y) + 35)
        continue;
      const t = Math.max(
        0,
        Math.min(1, (x * u + y * v) / (x * x + y * y || 1)),
      );
      const gap = Math.hypot(u - t * x, v - t * y);
      if (gap > 35 || gap >= (nearest?.gap ?? Infinity)) continue;
      const at = Math.round(t * mm);
      const exits = [arc(b, mm - at, flags)];
      if (flags & 1 || at === 0) exits.push(arc(a, at, flags));
      nearest = {
        gap,
        point: [lon + (t * x) / 84500, lat + (t * y) / 111100],
        exits,
      };
    }
    return nearest;
  }

  // One target uses A*. Multiple targets use Dijkstra. A reverse search
  // computes all final walks into one destination without reversing one-ways.
  paths(
    start: Anchor | Fix,
    ends: Anchor[],
    reverse = false,
    limitSeconds = 3600,
  ) {
    const output = new Map<number, Walk>();
    const gps = "accuracy" in start;
    if (reverse && gps) throw Error("GPS is an origin only");
    const { points } = this.data;
    const source = gps
      ? this.locate(start)
      : {
          point: points[start.node],
          gap: start.gap,
          exits: [arc(start.node, 0, 0)],
        };
    if (!source || !ends.length) return output;
    const pending = new Map(ends.map((e) => [e.node, e]));
    const target = pending.size === 1 ? points[ends[0].node] : null;
    const best = new Float64Array(points.length).fill(Infinity);
    const metres = new Float64Array(points.length).fill(Infinity);
    const parent = new Int32Array(points.length).fill(-1);
    const flags = new Uint8Array(points.length);
    const frontier = new Frontier();
    const add = (via: number, step: Arc, ms: number, mm: number) => {
      const n = step.to;
      if (
        ms > limitSeconds * 1000 ||
        ms > best[n] ||
        (ms === best[n] && mm >= metres[n])
      )
        return;
      best[n] = ms;
      metres[n] = mm;
      parent[n] = via;
      flags[n] = step.flags;
      const lower = target
        ? Math.floor(separation(points[n], target) * this.scale)
        : 0;
      frontier.push({ node: n, cost: ms, priority: ms + lower });
    };
    for (const exit of source.exits) add(-1, exit, exit.ms, exit.mm);
    const adj = reverse ? this.backward : this.forward;
    while (frontier.entries.length && pending.size) {
      const { node: n, cost } = frontier.pop();
      if (cost !== best[n]) continue;
      const end = pending.get(n);
      if (end) {
        const line: Point[] = [],
          segments: number[] = [];
        let steps = false,
          crossings = 0,
          inside = false;
        for (let at = n; at !== -1; at = parent[at]) {
          line.push(points[at]);
          if (
            parent[at] >= 0 ||
            (gps && separation(points[at], source.point) > 0.01)
          )
            segments.push(flags[at]);
          else continue;
          steps ||= Boolean(flags[at] & 2);
          const crossing = Boolean(flags[at] & 4);
          if (crossing && !inside) crossings++;
          inside = crossing;
        }
        if (gps && separation(line.at(-1)!, source.point) > 0.01)
          line.push(source.point);
        if (!reverse) {
          line.reverse();
          segments.reverse();
        }
        output.set(n, {
          points: line,
          segments,
          steps,
          crossings,
          metres: metres[n] / 1000,
          seconds: Math.ceil(cost / 1000),
          startGap: Math.ceil(reverse ? end.gap : source.gap),
          endGap: Math.ceil(reverse ? source.gap : end.gap),
        });
        pending.delete(n);
      }
      for (const edge of adj[n])
        add(n, edge, cost + edge.ms, metres[n] + edge.mm);
    }
    return output;
  }
}
