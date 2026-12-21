// Service dates are Eastern calendar labels (days since 1970-01-01).
// Keep phone time zones, daylight saving changes and GTFS service days separate.
const zone = "America/New_York";
const parts = new Intl.DateTimeFormat("en-US", {
  timeZone: zone,
  year: "numeric",
  month: "2-digit",
  day: "2-digit",
  hour: "2-digit",
  minute: "2-digit",
  hourCycle: "h23",
});
const time = new Intl.DateTimeFormat("en-US", {
  timeZone: zone,
  hour: "numeric",
  minute: "2-digit",
});
const weekday = new Intl.DateTimeFormat("en-US", {
  timeZone: zone,
  weekday: "short",
  month: "short",
  day: "numeric",
});
export function eastern(t: number) {
  const p = Object.fromEntries(
    parts
      .formatToParts(t * 1000)
      .map(({ type, value }) => [type, Number(value)]),
  );
  return {
    day: Date.UTC(p.year, p.month - 1, p.day) / 86400000,
    minute: p.hour * 60 + p.minute,
  };
}
export const dayCode = (day: number) =>
  new Date(day * 86400000).toISOString().slice(0, 10).replaceAll("-", "");
export const dayOfWeek = (day: number) => (((day + 4) % 7) + 7) % 7;
export const clock = (second: number) => time.format(second * 1000);
export const dayLabel = (second: number) => weekday.format(second * 1000);
export const dateText = (day: number) =>
  new Date(day * 86400000).toISOString().slice(0, 10);
export const timeText = (minute: number) =>
  String(Math.floor(minute / 60)).padStart(2, "0") +
  ":" +
  String(minute % 60).padStart(2, "0");
export function parseMinute(text: string) {
  if (!/^([01][0-9]|2[0-3]):[0-5][0-9]$/.test(text)) return;
  const [h, m] = text.split(":").map(Number);
  return h * 60 + m;
}
export function localInstant(day: number, minute: number) {
  if (
    !Number.isInteger(day) ||
    !Number.isInteger(minute) ||
    minute < 0 ||
    minute >= 1440
  )
    return;
  // These are the two modern UTC offsets in New Jersey. Verify the result,
  // return the first occurrence in the fall and reject the spring gap.
  for (const offset of [4, 5]) {
    const t = day * 86400 + minute * 60 + offset * 3600;
    const local = eastern(t);
    if (local.day === day && local.minute === minute) return t;
  }
}
export function serviceStart(day: number) {
  // GTFS counts from local noon minus twelve real hours, including on DST days.
  const noon = localInstant(day, 720);
  if (noon === undefined) throw Error("Invalid service day");
  return noon - 43200;
}
