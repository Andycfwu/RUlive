import { useMemo } from "react";
import { connect, horizon, journeys } from "../core/journey";
import type { Pair } from "../core/preferences";
import type { Fix, WalkRouter } from "../core/walking";
import type { usePlanner } from "./usePlanner";
import { stops } from "./network";
import { originFor, type Place } from "./places";

export type Source = { items: Place[]; router?: WalkRouter; fix: Fix | null };
export type Session = ReturnType<typeof usePlanner>;
export function useAdvice(
  { items, router, fix }: Source,
  pair: Pair,
  { table, now, feed }: Session,
  deadline?: number,
) {
  const origin = items.find((p) => p.id === pair.from);
  const dest = items.find((p) => p.id === pair.to);
  const anchor = originFor(pair, items, fix);
  const paths = useMemo(() => {
    if (!dest || (!origin && !anchor)) return;
    return connect(
      router,
      stops.map((s) => router?.platform(s)),
      { anchor, stop: origin?.stop },
      dest,
    );
  }, [anchor, dest, origin, router]);
  const result = useMemo(() => {
    if (!paths || !table || (deadline !== undefined && deadline <= now)) return;
    const end = deadline ?? now + horizon;
    const start = Math.max(now, end - horizon);
    const service = table.service(start, end, now, feed);
    const best = journeys(
      service,
      paths,
      start,
      end,
      deadline !== undefined,
    ).best;
    return { best, covered: service.covered };
  }, [paths, table, deadline, now, feed]);
  const plan = result?.best;
  const status =
    !anchor && pair.from === "here"
      ? "Use the location arrow or choose a fixed origin."
      : !table
        ? "Checking schedule…"
        : !paths
          ? "Check the saved places."
          : deadline !== undefined && deadline <= now
            ? "Arrival target has passed."
            : !plan
              ? result?.covered
                ? "No trip found in this window."
                : "No schedule for this date."
              : plan.legs.length === 0
                ? "Estimated walk"
                : plan.legs.some(
                      (l) =>
                        l.from.basis === "predicted" ||
                        l.to.basis === "predicted",
                    )
                  ? "Includes TripShot predictions"
                  : "Scheduled times";
  return {
    plan,
    status:
      plan && paths?.nearbyGap ? status + " · No direct walk mapped" : status,
  };
}
