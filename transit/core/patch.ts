import type { Prediction, ResponseData } from "./contracts.ts";

type Board = ResponseData<"arrivals">;
type Patch = {
  timestamp: number;
  now: number;
  base: number;
  rows: (Prediction | [number, number, number])[];
};
export function atStop(board: Board | null, stop: string | null): Board | null {
  if (!board || !stop) return board;
  const { notices: _notices, ...scoped } = board;
  return {
    ...scoped,
    arrivals: board.arrivals.filter((row) => row.stop === stop),
  };
}
// Trip + pattern + stop + vehicle identifies reusable metadata. The new order
// replaces the old one, including removals and repeated calls at a terminal.
const identity = (r: Prediction) =>
  JSON.stringify([
    r.route,
    r.pattern,
    r.stop,
    r.trip,
    r.id,
    r.label,
    r.sequence,
    r.serviceDate,
  ]);
export function patch(before: Board, after: Board): Patch {
  const index = new Map(before.arrivals.map((r, i) => [identity(r), i]));
  return {
    timestamp: after.timestamp,
    now: after.now,
    base: before.timestamp,
    rows: after.arrivals.map((r) => {
      const i = index.get(identity(r));
      return i === undefined ? r : [i, r.at, r.time];
    }),
  };
}
export function applyPatch(before: Board | null, delta: Patch): Board {
  if (
    !before ||
    before.timestamp !== delta.base ||
    !(delta.timestamp > delta.base)
  )
    throw Error("Resync required");
  return {
    timestamp: delta.timestamp,
    now: delta.now,
    arrivals: delta.rows.map((r) => {
      if (!Array.isArray(r)) return r;
      const [i, at, time] = r;
      if (
        !Number.isInteger(i) ||
        !before.arrivals[i] ||
        !Number.isSafeInteger(at) ||
        !Number.isFinite(time)
      )
        throw Error("Invalid arrival delta");
      return { ...before.arrivals[i], at, time };
    }),
  };
}
