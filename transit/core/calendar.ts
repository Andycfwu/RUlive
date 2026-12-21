// Deliberately small, local iCalendar subset. Do not fetch remote attachments,
// accept invitations, or silently reinterpret unsupported recurrence rules.
import { dateText, dayOfWeek, eastern, localInstant } from "./campusTime.ts";
import type { Lesson } from "./preferences.ts";
import type { Occurrence } from "./classes.ts";

export type Candidate = Pick<
  Lesson,
  "name" | "start" | "end" | "minute" | "days" | "skip"
> & { location: string };
type Field = { name: string; param: string; value: string };
const weekday = ["SU", "MO", "TU", "WE", "TH", "FR", "SA"];
const plain = (s: string) =>
  s
    .replace(/\\([\\,;nN])/g, (_, x) => (/[nN]/.test(x) ? " " : x))
    .replace(/\s+/g, " ")
    .trim();
const escapeText = (s: string) =>
  s.replace(/[\r\n]+/g, " ").replace(/[\\;,]/g, "\\$&");
const stamp = (t: number) =>
  new Date(t * 1000).toISOString().slice(0, 19).replace(/[-:]/g, "") + "Z";
function dayNumber(s: string) {
  const iso = s.slice(0, 4) + "-" + s.slice(4, 6) + "-" + s.slice(6, 8);
  const d = Date.parse(iso) / 86400000;
  return Number.isInteger(d) && d >= 18000 && d <= 50000 && dateText(d) === iso
    ? d
    : undefined;
}
function date(field: Field) {
  const zone = field.param.match(/(?:^|;)TZID="?([^";]+)"?/i)?.[1];
  if (zone && !["America/New_York", "US/Eastern"].includes(zone)) return;
  const m = /^(\d{8})T([01]\d|2[0-3])([0-5]\d)([0-5]\d)?(Z?)$/.exec(
    field.value,
  );
  if (!m || (zone && m[5])) return;
  const day = dayNumber(m[1]),
    minute = Number(m[2]) * 60 + Number(m[3]);
  if (day === undefined) return;
  if (m[5]) {
    const seconds = day * 86400 + minute * 60 + Number(m[4] ?? 0);
    return { ...eastern(seconds), utc: true };
  }
  if (localInstant(day, minute) === undefined) return;
  return { day, minute, utc: false };
}
function parseEvent(fields: Field[]): Candidate | undefined {
  const get = (name: string) => fields.find((f) => f.name === name);
  const first = get("DTSTART");
  if (
    !first ||
    get("RDATE") ||
    get("EXRULE") ||
    get("RECURRENCE-ID") ||
    get("STATUS")?.value.toUpperCase() === "CANCELLED"
  )
    return;
  if (
    ["DTSTART", "RRULE"].some(
      (k) => fields.filter((f) => f.name === k).length > 1,
    )
  )
    return;
  const start = date(first);
  if (!start) return;
  const rule = get("RRULE");
  let days = [dayOfWeek(start.day)],
    end = start.day;
  if (rule) {
    if (start.utc) return; // a repeating UTC hour is not a fixed campus hour
    const values = new Map<string, string>();
    for (const item of rule.value.toUpperCase().split(";")) {
      const [key, value] = item.split("=");
      if (
        !value ||
        values.has(key) ||
        !["FREQ", "BYDAY", "INTERVAL", "WKST", "UNTIL", "COUNT"].includes(key)
      )
        return;
      values.set(key, value);
    }
    if (
      values.get("FREQ") !== "WEEKLY" ||
      (values.get("INTERVAL") ?? "1") !== "1"
    )
      return;
    if (values.has("BYDAY"))
      days = values
        .get("BYDAY")!
        .split(",")
        .map((d) => weekday.indexOf(d));
    if (
      days.includes(-1) ||
      !days.includes(dayOfWeek(start.day)) ||
      days.length !== new Set(days).size
    )
      return;
    const until = values.get("UNTIL"),
      count = values.get("COUNT");
    if (until && count) return;
    if (until) {
      if (/^\d{8}$/.test(until)) end = dayNumber(until) ?? -1;
      else {
        const through = date({ name: "UNTIL", value: until, param: "" });
        if (!through) return;
        end = through.day - Number(through.minute < start.minute);
      }
    } else if (count) {
      let remaining = Number(count);
      if (!Number.isInteger(remaining) || remaining < 1 || remaining > 730)
        return;
      for (end = start.day; end <= start.day + 730; end++)
        if (days.includes(dayOfWeek(end)) && !--remaining) break;
    } else return; // ask for a manual end date on unbounded series
    if (end < start.day || end > start.day + 730) return;
  }
  const skip = new Set<number>();
  for (const field of fields.filter((f) => f.name === "EXDATE")) {
    for (const value of field.value.split(",")) {
      if (/^\d{8}$/.test(value)) {
        const d = dayNumber(value);
        if (d === undefined) return;
        skip.add(d);
      } else {
        const at = date({ ...field, value });
        if (!at || at.minute !== start.minute) return;
        skip.add(at.day);
      }
      if (skip.size > 120) return;
    }
  }
  return {
    name: plain(get("SUMMARY")?.value ?? "Class").slice(0, 80) || "Class",
    location: plain(get("LOCATION")?.value ?? "").slice(0, 180),
    days,
    minute: start.minute,
    start: start.day,
    end,
    skip: [...skip],
  };
}

export function calendarClasses(text: string) {
  if (
    text.length > 1024 * 1024 ||
    !/^BEGIN:VCALENDAR\s*$/im.test(text) ||
    !/^END:VCALENDAR\s*$/im.test(text) ||
    /^METHOD:CANCEL\s*$/im.test(text)
  )
    throw Error("Choose an iCalendar file under 1 MB.");
  const items: Field[][] = [];
  let list: Field[] | undefined,
    depth = 0;
  const ids = new Map<string, number>();
  for (const line of text.replace(/\r?\n[ \t]/g, "").split(/\r?\n/)) {
    if (/^BEGIN:VEVENT$/i.test(line)) {
      list = [];
      depth = 0;
      continue;
    }
    if (!list) continue;
    if (/^END:VEVENT$/i.test(line)) {
      if (items.length >= 500)
        throw Error("Choose a calendar with at most 500 events.");
      const uid = list.find((f) => f.name === "UID")?.value;
      if (uid) ids.set(uid, (ids.get(uid) ?? 0) + 1);
      items.push(list);
      list = undefined;
      continue;
    }
    if (/^BEGIN:/i.test(line)) {
      depth++;
      continue;
    }
    if (/^END:/i.test(line)) {
      depth--;
      continue;
    }
    if (depth) continue;
    const i = line.indexOf(":");
    if (i < 0) continue;
    const [name, ...params] = line.slice(0, i).split(";");
    if (
      ![
        "UID",
        "DTSTART",
        "RRULE",
        "RDATE",
        "EXRULE",
        "RECURRENCE-ID",
        "STATUS",
        "EXDATE",
        "LOCATION",
        "SUMMARY",
      ].includes(name.toUpperCase())
    )
      continue;
    list.push({
      name: name.toUpperCase(),
      param: params.join(";"),
      value: line.slice(i + 1),
    });
  }
  const events: Candidate[] = [];
  for (const fields of items) {
    const uid = fields.find((f) => f.name === "UID")?.value;
    if (uid && ids.get(uid)! > 1) continue;
    const event = parseEvent(fields);
    if (event) events.push(event);
  }
  return { events, skipped: items.length - events.length };
}
function fold(line: string) {
  const encoder = new TextEncoder();
  let out = "",
    size = 0;
  for (const ch of line) {
    const bytes = encoder.encode(ch).length;
    if (size + bytes > 75) {
      out += "\r\n ";
      size = 1;
    }
    out += ch;
    size += bytes;
  }
  return out;
}
// Export one reviewed trip as a static calendar reminder. Calendar apps may
// override alarms. No account access or background notification service.
export function leaveFile(event: Occurrence, leave: number, now: number) {
  if (
    !Number.isFinite(leave) ||
    leave < now ||
    leave >= event.at ||
    !/^[a-zA-Z0-9-]{1,80}$/.test(event.lesson.id)
  )
    throw Error("Invalid reminder");
  const name = escapeText(event.lesson.name);
  return [
    "BEGIN:VCALENDAR",
    "VERSION:2.0",
    "PRODID:-//RuLive//Transit//EN",
    "BEGIN:VEVENT",
    "UID:" + event.lesson.id + "-" + event.at + "@transit.rulive.local",
    "DTSTAMP:" + stamp(now),
    "DTSTART:" + stamp(leave),
    "DTEND:" + stamp(event.at),
    "SUMMARY:Leave for " + name,
    "DESCRIPTION:Static travel estimate. Check RuLive for updated departures.",
    "BEGIN:VALARM",
    "ACTION:DISPLAY",
    "TRIGGER:PT0S",
    "DESCRIPTION:Leave for " + name,
    "END:VALARM",
    "END:VEVENT",
    "END:VCALENDAR",
    "",
  ]
    .map(fold)
    .join("\r\n");
}
