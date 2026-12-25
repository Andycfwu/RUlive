import type { Point } from "./network";
import type { Vehicle } from "./useRealtime";

// Local east/north scales in metres per degree around New Brunswick.
const east = 84500,
  north = 111100;
const distance = (a: number[], b: number[]) =>
  Math.hypot((a[0] - b[0]) * east, (a[1] - b[1]) * north);

type Track = {
  line: number[][];
  meters: number[];
  length: number;
  loop: boolean;
};
const tracks = new WeakMap<number[][], Track>();
function measure(line: number[][]) {
  let track = tracks.get(line);
  if (!track) {
    const meters = [0];
    for (let i = 1; i < line.length; i++)
      meters.push(meters[i - 1] + distance(line[i - 1], line[i]));
    track = {
      line,
      meters,
      length: meters.at(-1)!,
      loop: distance(line[0], line.at(-1)!) < 1,
    };
    tracks.set(line, track);
  }
  return track;
}

// Retain nearby alternatives at crossings and shared outbound/return roads.
function matches(track: Track, point: Point) {
  const { line, meters } = track;
  const hits: { offset: number; error: number }[] = [];
  for (let i = 1; i < line.length; i++) {
    const a = line[i - 1],
      b = line[i];
    const dx = (b[0] - a[0]) * east,
      dy = (b[1] - a[1]) * north;
    const x = (point[0] - a[0]) * east,
      y = (point[1] - a[1]) * north;
    const square = dx * dx + dy * dy;
    if (!square) continue;
    const t = Math.max(0, Math.min(1, (x * dx + y * dy) / square));
    const error = Math.hypot(x - t * dx, y - t * dy);
    if (error <= 35)
      hits.push({
        offset: meters[i - 1] + t * (meters[i] - meters[i - 1]),
        error,
      });
  }
  hits.sort((a, b) => a.error - b.error);
  return hits.filter((h) => h.error <= hits[0].error + 8);
}

// Sample the test vehicle on the same measured shape as marker motion.
export function sampleRoute(
  line: Point[],
  start: number,
  delta: number,
): Point {
  const track = measure(line);
  if (!track.length) return line[start];
  const d = (track.meters[start] + delta) % track.length;
  return pointAt(track, d < 0 ? d + track.length : d);
}

function pointAt(track: Track, offset: number): Point {
  const { meters, line, length } = track;
  if (offset > length) offset %= length;
  let lo = 0,
    hi = line.length - 1;
  while (hi - lo > 1) {
    const mid = (lo + hi) >> 1;
    if (meters[mid] <= offset) lo = mid;
    else hi = mid;
  }
  const t = (offset - meters[lo]) / (meters[hi] - meters[lo] || 1);
  const a = line[lo],
    b = line[hi];
  return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
}

export type Motion = {
  report: Vehicle;
  track: Track;
  from: number;
  to: number;
  start: number;
  duration: number;
  // Only "to" is the matched report. Estimates never feed back into speed.
  reliable?: boolean;
  speed?: number;
  prediction?: { meters: number; duration: number; expires: number };
};
function offsetAt(m: Motion, now: number) {
  // An overdue update must not leave a guessed location on the map.
  if (m.prediction && now >= m.prediction.expires) return m.to;
  const extra = now - m.start - m.duration;
  if (m.prediction && extra > 0) {
    const t = Math.min(1, extra / m.prediction.duration);
    return m.to + m.prediction.meters * t;
  }
  if (!m.duration) return m.to;
  const t = Math.min(1, Math.max(0, (now - m.start) / m.duration));
  // Start moving immediately, then settle with zero velocity at the fix.
  const progress = t + t * t * (1 - t);
  return m.from + (m.to - m.from) * progress;
}
export function position(m: Motion, now: number): Point {
  return m.to < 0 ? m.report.point : pointAt(m.track, offsetAt(m, now));
}

// Heading follows the scheduled direction even during a backwards correction.
// Sample approximately one vehicle length across bends and wrap at a loop seam.
export function roadPose(m: Motion, now: number) {
  const { track } = m;
  if (m.to < 0 || track.length < 12) return null;
  const meters = offsetAt(m, now);
  const sample = (d: number) =>
    pointAt(
      track,
      track.loop
        ? (d + track.length) % track.length
        : Math.max(0, Math.min(d, track.length)),
    );
  const a = sample(meters - 6),
    b = sample(meters + 6);
  if (distance(a, b) < 1) return null;
  return {
    meters,
    bearing: Math.atan2((b[0] - a[0]) * east, (b[1] - a[1]) * north),
  };
}
export function endTime(m: Motion) {
  return m.start + m.duration + (m.prediction?.duration ?? 0);
}

type Context = { age: number; stops: Point[] };

export function updateMotion(
  previous: Motion | undefined,
  report: Vehicle,
  line: number[][],
  now: number,
  context?: Context,
): Motion {
  const track = measure(line);
  const same =
    previous &&
    previous.track === track &&
    previous.report.route === report.route &&
    previous.report.pattern === report.pattern &&
    previous.report.label === report.label &&
    previous.report.id === report.id;
  if (same && report.time <= previous.report.time) return previous;
  const candidates = matches(track, report.point);
  const target = candidates[0]?.offset ?? -1;
  const reliable =
    !!context?.stops.length &&
    context.age >= 0 &&
    context.age <= 10 &&
    target >= 0 &&
    candidates[0].error <= 15 &&
    !candidates.some((hit) => Math.abs(hit.offset - target) > 25);
  const reset: Motion = {
    reliable,
    report,
    track,
    from: target,
    to: target,
    start: now,
    duration: 0,
  };
  if (!previous || !same || previous.to < 0 || target < 0) return reset;
  const elapsed = report.time - previous.report.time;
  if (elapsed > 35) return reset;
  const last = pointAt(track, previous.to);
  // Ignore small GPS drift, measured from the held target so slow motion accumulates.
  const chord = distance(last, pointAt(track, target));
  const displayed = offsetAt(previous, now);
  if (chord < 4) {
    if (previous.prediction && displayed > previous.to)
      return { ...reset, from: displayed, to: previous.to, duration: 500 };
    return {
      ...previous,
      report,
      reliable,
      speed: undefined,
      prediction: undefined,
    };
  }
  // Match the new report from the last confirmed point, even if the marker
  // has already advanced beyond it. Use the estimate only for visual continuity.
  const current = previous.prediction ? previous.to : displayed;
  const startOffset = track.loop ? current % track.length : current;
  const limit = Math.min(elapsed * 35 + 20, chord * 3 + 35);
  let best = Infinity;
  let result: Motion = reset;
  // An initial snap can pick the wrong side of an overlapping segment.
  // Only allow a new origin if it is effectively the same displayed point.
  const origins = [
    { offset: startOffset, error: 0 },
    ...matches(track, pointAt(track, current)).filter((h) => h.error < 2),
  ];
  for (const origin of origins) {
    for (const hit of candidates) {
      let travel = hit.offset - origin.offset;
      if (travel < 0 && track.loop) travel += track.length;
      if (travel <= 0 || travel > limit || travel < chord - 12) continue;
      const score =
        hit.error +
        origin.error +
        Math.abs(travel - chord) * 0.04 +
        (origin === origins[0] ? 0 : 3);
      if (score >= best) continue;
      best = score;
      result = {
        reliable,
        report,
        track,
        from: origin.offset,
        to: origin.offset + travel,
        start: now,
        // The report is already in the past. Spend less time on short hops,
        // never more than one report interval or three seconds on a long one.
        duration: Math.min(3000, elapsed * 1000, 500 + travel * 12),
      };
    }
  }
  if (result === reset) return reset;
  const travel = result.to - result.from;
  if (previous.prediction) {
    // A changed branch or seam cannot share the estimated coordinate system.
    if (result.from !== current) return result;
    result.from = displayed;
    if (displayed > result.to) {
      result.duration = 500;
      return result;
    }
  }

  if (
    !context ||
    !reliable ||
    !previous.reliable ||
    elapsed < 5 ||
    elapsed > 22 ||
    Math.abs(previous.to - startOffset) > 0.01 ||
    result.to > track.length ||
    Math.abs(target - result.to) > 2
  )
    return result;

  const speed = travel / elapsed;
  if (speed < 2.5 || speed > 22) return result;
  result.speed = speed;
  if (
    !previous.speed ||
    Math.min(speed, previous.speed) < 0.5 * Math.max(speed, previous.speed)
  )
    return result;

  // Route distance is at least straight-line distance. This conservative
  // clearance works even on shared roads and when stop pins are off the line.
  const point = pointAt(track, result.to);
  const clearance = Math.min(
    track.length - result.to,
    ...context.stops.map((stop) => distance(point, stop) - 25),
  );
  const seconds = Math.min(6, 15 - context.age - result.duration / 1000);
  const pace = 0.75 * Math.min(previous.speed, speed);
  const meters = Math.min(45, clearance, seconds * pace);
  if (meters >= 4)
    result.prediction = {
      meters,
      duration: (1000 * meters) / pace,
      expires: now + (25 - context.age) * 1000,
    };
  return result;
}
