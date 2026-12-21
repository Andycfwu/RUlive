import type { Point } from "./contracts.ts";
import type { Walk } from "./walking.ts";
import { separation } from "./walking.ts";

type Candidate = {
  position: number;
  point: Point;
  cost: number;
  gap: number;
  prior?: Candidate;
};
export type Cut = { position: number; point: Point; gap: number };
// Match the entire ordered stop pattern to a shape. A nearest-vertex lookup
// alone can pick the wrong pass through a terminal or an overlapping loop.
export function alignShape(
  line: Point[],
  stops: Point[],
  maxGap = 75,
): Cut[] | undefined {
  let previous: Candidate[] = [];
  for (const [order, stop] of stops.entries()) {
    const candidates: Candidate[] = [];
    let cursor = 0,
      best: Candidate | undefined;
    for (let j = 1; j < line.length; j++) {
      const a = line[j - 1],
        b = line[j];
      const x = (b[0] - a[0]) * 84500,
        y = (b[1] - a[1]) * 111100;
      const u = (stop[0] - a[0]) * 84500,
        v = (stop[1] - a[1]) * 111100;
      const t = Math.max(
        0,
        Math.min(1, (x * u + y * v) / (x * x + y * y || 1)),
      );
      const gap = Math.hypot(u - t * x, v - t * y);
      if (gap > maxGap) continue;
      const position = j - 1 + t;
      while (
        cursor < previous.length &&
        previous[cursor].position < position - 1e-6
      ) {
        const candidate = previous[cursor++];
        if (!best || candidate.cost < best.cost) best = candidate;
      }
      if (order && !best) continue;
      const point: Point = [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
      candidates.push({
        position,
        point,
        gap,
        cost: gap * gap + (best?.cost ?? 0),
        prior: best,
      });
    }
    if (!candidates.length) return;
    previous = candidates;
  }
  let curr: Candidate | undefined;
  for (const c of previous) if (!curr || c.cost < curr.cost) curr = c;
  const cuts: Cut[] = [];
  while (curr) {
    const { position, point, gap } = curr;
    cuts.push({ position, point, gap });
    curr = curr.prior;
  }
  return cuts.reverse();
}
export function section(line: Point[], from: Cut, to: Cut) {
  if (to.position <= from.position) throw Error("Stops out of order");
  return [
    from.point,
    ...line.slice(Math.floor(from.position) + 1, Math.ceil(to.position)),
    to.point,
  ];
}

const compass = [
  "north",
  "northeast",
  "east",
  "southeast",
  "south",
  "southwest",
  "west",
  "northwest",
];
function bearing(a: Point, b: Point) {
  return (
    (Math.atan2((b[0] - a[0]) * 84500, (b[1] - a[1]) * 111100) * 180) / Math.PI
  );
}
const change = (a: number, b: number) => ((b - a + 540) % 360) - 180;
export type Cue = { action: string; metres: number };
// Summarize mapped bends. Keep stairs and crossings separate from ordinary
// paths even if the bearing stays unchanged. Never invent a street name.
export function walkingCues(walk: Walk) {
  const { points, segments } = walk;
  const parts: { heading: number; metres: number; flags: number }[] = [];
  for (let i = 1; i < points.length; i++) {
    const a = points[i - 1],
      b = points[i],
      metres = separation(a, b);
    if (metres < 0.05) continue;
    const heading = bearing(a, b),
      flags = segments[i - 1] & 6;
    const last = parts.at(-1);
    const turn = last ? change(last.heading, heading) : 0;
    if (
      last &&
      last.flags === flags &&
      (flags !== 0 || Math.abs(turn) < 42 || last.metres < 4)
    ) {
      last.heading += (turn * metres) / (metres + last.metres);
      last.heading = change(0, last.heading);
      last.metres += metres;
    } else parts.push({ heading, metres, flags });
  }
  return parts.map(({ heading, metres, flags }, i): Cue => {
    const turn = i ? change(parts[i - 1].heading, heading) : 0;
    const direction = compass[(Math.round(heading / 45) + 8) % 8];
    const action =
      flags & 2
        ? "Take the steps"
        : flags & 4
          ? "Use the mapped crossing"
          : !i
            ? "Head " + direction
            : Math.abs(turn) > 155
              ? "Follow the bend " + direction
              : Math.abs(turn) < 35
                ? "Continue " + direction
                : (turn > 0 ? "Turn right" : "Turn left") + " · " + direction;
    return { action, metres: Math.max(1, Math.round(metres)) };
  });
}
