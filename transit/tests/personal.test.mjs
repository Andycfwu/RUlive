import assert from "node:assert/strict";
import test from "node:test";
import { calendarClasses, leaveFile } from "../core/calendar.ts";
import {
  nextClass,
  upcoming,
  leaveReminder,
  commute,
  relevant,
} from "../core/classes.ts";
import { blank, validLesson, readPreferences } from "../core/preferences.ts";
import { localInstant, clock } from "../core/campusTime.ts";
const friday = Date.parse("2027-03-12") / 86400000;
const lesson = {
  from: "s:10071",
  to: "b:251382286",
  id: "x",
  name: "Math",
  minute: 600,
  days: [1, 3, 5],
  start: friday,
  end: friday + 65,
  skip: [],
  remind: true,
};
const now = localInstant(friday, 480);
test("validate local favorites and class records without persisting coordinates or raw calendar fields", () => {
  assert.equal(readPreferences("{bad"), blank);
  assert.equal(readPreferences('{"schema":9}'), blank);
  assert.equal(validLesson(lesson), true);
  const stored = readPreferences(
    JSON.stringify({
      schema: 1,
      stars: ["s:10071", "b:12", "r:All Campus", "s:10071", "bad", null],
      trips: [{ ...lesson, coordinates: [1, 2] }, null],
      classes: [
        { ...lesson, raw: "private" },
        lesson,
        { ...lesson, id: "b", minute: -1 },
        null,
      ],
      notify: 1,
    }),
  );
  assert.deepEqual(stored.stars, ["s:10071", "b:12", "r:All Campus"]);
  assert.deepEqual(stored.trips, [{ from: lesson.from, to: lesson.to }]);
  assert.deepEqual(stored.classes, [lesson]);
  assert.equal(stored.notify, false);
  assert.equal(validLesson({ ...lesson, from: "here" }), true);
  assert.equal(validLesson({ ...lesson, to: "here" }), false);
  assert.equal(validLesson({ ...lesson, start: lesson.end + 1 }), false);
});
test("upcoming classes follow Eastern clocks including spring changes, skip dates and apply the early margin", () => {
  const [a, b] = upcoming(
    [{ ...lesson, skip: [friday, friday + 3] }, lesson],
    now,
  );
  assert.equal(a.at, localInstant(friday, 600));
  assert.equal(a.deadline, a.at - 300);
  assert.equal(b.at, localInstant(friday + 5, 600));
  assert.equal(clock(b.at), "10:00 AM");
  assert.equal(b.at - a.at, 5 * 86400 - 3600);
  assert.equal(nextClass({ ...lesson, end: friday }, a.at), undefined);
  assert.equal(commute([lesson], now).pair.to, lesson.to);
  assert.deepEqual(commute([lesson], now + 6 * 3600).pair, {
    from: lesson.to,
    to: lesson.from,
  });
  assert.equal(
    commute([{ ...lesson, from: "here" }], now + 6 * 3600).pair.from,
    "here",
  );
});
test("leave-now is opt-in and requires a timely feasible route", () => {
  const event = nextClass(lesson, now);
  const plan = { legs: [], leave: now + 45, arrive: event.deadline };
  assert.match(leaveReminder(event, plan, now).title, /Leave now for Math/);
  assert.equal(leaveReminder(event, undefined, now), undefined);
  assert.equal(
    leaveReminder(event, { ...plan, arrive: event.at }, now),
    undefined,
  );
  assert.equal(
    leaveReminder(event, { ...plan, leave: now + 90 }, now),
    undefined,
  );
  assert.equal(
    leaveReminder(
      { ...event, lesson: { ...lesson, remind: false } },
      plan,
      now,
    ),
    undefined,
  );
});
test("only subscribed routes, stops or the matched class trip receive disruption messages", () => {
  const skip = {
    trip: "one",
    kind: "skipped",
    date: "20270312",
    route: "B",
    stops: [1],
  };
  const canceled = {
    ...skip,
    trip: "two",
    route: "LX",
    kind: "canceled",
    stops: [0],
  };
  const changes = [skip, canceled],
    stops = [{ id: "a" }, { id: "b" }];
  assert.deepEqual(relevant(changes, ["r:LX"], stops), [canceled]);
  assert.deepEqual(relevant(changes, ["s:b"], stops), [skip]);
  assert.deepEqual(relevant(changes, ["b:1"], stops), []);
  assert.deepEqual(
    relevant(changes, [], stops, {
      legs: [
        {
          run: { id: "one", date: "20270312" },
          from: { stop: 1 },
          to: { stop: 3 },
        },
      ],
    }),
    [skip],
  );
});
const wrap = (rows) =>
  "BEGIN:VCALENDAR\r\nVERSION:2.0\r\n" +
  rows.map((x) => "BEGIN:VEVENT\r\n" + x + "\r\nEND:VEVENT\r\n").join("") +
  "END:VCALENDAR\r\n";
const recurring =
  "UID:abc\r\nDTSTART;TZID=America/New_York:20270312T100000\r\nSUMMARY:Linear\\, alge\r\n bra\r\nLOCATION:Scott Hall\\; 12\r\nRRULE:FREQ=WEEKLY;BYDAY=MO,WE,FR;UNTIL=20270514T140000Z\r\nEXDATE;TZID=America/New_York:20270315T100000";
test("iCalendar preview folds lines, handles weekly exceptions and ignores embedded alarms", () => {
  const { events, skipped } = calendarClasses(
    wrap([
      recurring + "\r\nBEGIN:VALARM\r\nSUMMARY:Ignore this\r\nEND:VALARM",
      "DTSTART:20270316T120000Z",
    ]),
  );
  assert.equal(skipped, 0);
  assert.deepEqual(events[0], {
    name: "Linear, algebra",
    location: "Scott Hall; 12",
    days: [1, 3, 5],
    minute: 600,
    start: friday,
    end: friday + 63,
    skip: [friday + 3],
  });
  assert.equal(events[1].minute, 480);
  const counted = calendarClasses(
    wrap([recurring.replace(/UNTIL=[^\r]+/, "COUNT=3")]),
  );
  assert.equal(counted.events[0].end, friday + 5);
});
test("skip canceled events, recurrence overrides, unsupported zones, unbounded series and all-day entries", () => {
  const rows = [
    recurring,
    recurring + "\r\nRECURRENCE-ID:20270319T140000Z",
    "STATUS:CANCELLED\r\nDTSTART:20270319T140000Z",
    "DTSTART;TZID=Europe/London:20270316T080000",
    "DTSTART:20270312T100000\r\nRRULE:FREQ=WEEKLY",
    "DTSTART;VALUE=DATE:20270316",
    "DTSTART:20270312T100000Z\r\nRRULE:FREQ=WEEKLY;COUNT=12",
  ];
  assert.deepEqual(calendarClasses(wrap(rows)), {
    events: [],
    skipped: rows.length,
  });
  assert.throws(() => calendarClasses("invalid"));
});
test("export just the reviewed reminder with escaped text and folded UTF-8", () => {
  const event = nextClass(
    { ...lesson, name: "中文".repeat(20) + ",M\r\nATTENDEE:ignored;" },
    now,
  );
  const file = leaveFile(event, now + 1800, now);
  assert.match(file, /DTSTART:20270312T133000Z/);
  assert.match(file, /TRIGGER:PT0S/);
  assert.doesNotMatch(file, /\r\nATTENDEE:|s:10071|b:251382286/);
  for (const line of file.split("\r\n"))
    assert.ok(Buffer.byteLength(line) <= 75);
  assert.throws(() => leaveFile(event, event.at, now));
});
