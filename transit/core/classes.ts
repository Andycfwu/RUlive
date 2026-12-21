import { dayOfWeek, eastern, localInstant } from "./campusTime.ts";
import type { Pair, Lesson } from "./preferences.ts";
import type { Change } from "./timetable.ts";
import type { Plan } from "./journey.ts";
export const early = 5 * 60;

export function nextClass(lesson: Lesson, now: number) {
  const today = eastern(now).day;
  for (let d = Math.max(lesson.start, today); d <= lesson.end; d++) {
    if (!lesson.days.includes(dayOfWeek(d)) || lesson.skip.includes(d))
      continue;
    const at = localInstant(d, lesson.minute);
    if (at && at > now) return { lesson, at, deadline: at - early };
  }
}
export type Occurrence = NonNullable<ReturnType<typeof nextClass>>;
export function upcoming(classes: Lesson[], now: number) {
  return classes
    .flatMap((c) => nextClass(c, now) ?? [])
    .sort((a, b) => a.at - b.at);
}
// The first saved fixed trip is a morning commute. Its reverse is a
// suggestion after noon. Never pretend a past location is a saved endpoint.
export function commute(trips: Pair[], now: number) {
  const trip = trips[0];
  if (!trip) return;
  const reverse = eastern(now).minute >= 720 && trip.from !== "here";
  return {
    pair: reverse ? { from: trip.to, to: trip.from } : trip,
    label: reverse
      ? "Return trip"
      : trip.from === "here"
        ? "From here"
        : "Morning trip",
  };
}
export function relevant(
  changes: Change[],
  stars: string[],
  stops: { id: string }[],
  plan?: Plan,
) {
  const routes = new Set(
    stars.filter((s) => s.startsWith("r:")).map((x) => x.slice(2)),
  );
  const places = new Set(
    stars.filter((s) => s.startsWith("s:")).map((x) => x.slice(2)),
  );
  return changes.filter(
    (n) =>
      routes.has(n.route) ||
      n.stops.some((i) => places.has(stops[i]?.id)) ||
      plan?.legs.some(
        (l) =>
          l.run.id === n.trip &&
          l.run.date === n.date &&
          (n.kind === "canceled" ||
            n.stops.some((i) => l.from.stop === i || l.to.stop === i)),
      ),
  );
}
export type Reminder = { key: string; title: string; text: string };
export function leaveKey(event: Occurrence) {
  return "leave-" + event.lesson.id + "-" + event.at;
}
export function leaveReminder(
  event: Occurrence,
  plan: Plan | undefined,
  now: number,
): Reminder | undefined {
  if (
    !event.lesson.remind ||
    !plan ||
    now > event.deadline ||
    plan.arrive > event.deadline ||
    plan.leave > now + 60 ||
    plan.leave < now - 30
  )
    return;
  const lines = plan.legs.map((l) => l.run.route).join(" → ");
  const basis = plan.legs.length
    ? plan.legs.some((l) => l.from.basis === "predicted")
      ? "TripShot estimate"
      : "Schedule estimate"
    : "Walking estimate";
  return {
    key: leaveKey(event),
    title: "Leave now for " + event.lesson.name,
    text: [lines, basis].filter(Boolean).join(" · "),
  };
}
