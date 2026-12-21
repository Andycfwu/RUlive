import type { Disruption, ResponseData } from "./contracts.ts";

// One group per run. No rider details, vehicle IDs, labels or GPS traces.
// Calls are packed as [stop index, sequence or -1, arrival, observation].
export type PlanningFeed = {
  now: number;
  timestamp: number;
  version: string;
  updates: [trip: string, date: string | null, calls: number[]][];
  notices: Disruption[];
};
export function compactFeed(
  board: ResponseData<"arrivals">,
  version: string,
  stops: Map<string, number>,
): PlanningFeed {
  const groups = new Map<string, PlanningFeed["updates"][number]>();
  for (const row of board.arrivals) {
    const stop = stops.get(row.stop);
    if (stop === undefined || row.at <= board.now || row.at > board.now + 5400)
      continue;
    const key = JSON.stringify([row.trip, row.serviceDate]);
    if (!groups.has(key))
      groups.set(key, [row.trip, row.serviceDate ?? null, []]);
    groups.get(key)![2].push(stop, row.sequence ?? -1, row.at, row.time);
  }
  return {
    now: board.now,
    timestamp: board.timestamp,
    version,
    updates: [...groups.values()],
    notices: board.notices ?? [],
  };
}
