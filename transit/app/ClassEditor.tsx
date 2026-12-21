import { useState } from "react";
import { ChevronRight, Search, CalendarDays } from "lucide-react";
import { calendarClasses, type Candidate } from "../core/calendar";
import { nextClass } from "../core/classes";
import {
  dateText,
  dayOfWeek,
  eastern,
  parseMinute,
  timeText,
} from "../core/campusTime";
import { validLesson, type Lesson } from "../core/preferences";
import { searchPlaces, type Place, type Request } from "./places";

export const dayNames = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
const asDay = (s: string) => Date.parse(s) / 86400000;
const today = () => eastern(Date.now() / 1000).day;
export function newLesson(pair: Request, imported?: Candidate): Lesson {
  const when = pair.timing?.mode === "arrive" ? pair.timing : undefined;
  const start = imported?.start ?? (when ? asDay(when.date) : today());
  return {
    from: pair.from,
    to: pair.to,
    id: Array.from(crypto.getRandomValues(new Uint32Array(4))).join("-"),
    name: imported?.name ?? "",
    start,
    end: imported?.end ?? start + 112,
    days: imported?.days ?? [dayOfWeek(start)],
    minute:
      imported?.minute ?? (when ? parseMinute(when.time) : undefined) ?? 540,
    skip: imported?.skip ?? [],
    remind: false,
  };
}
function PlacePicker({
  name,
  items,
  selected,
  onPick,
  allowHere,
}: {
  name: string;
  items: Place[];
  selected: string;
  onPick: (s: string) => void;
  allowHere?: boolean;
}) {
  const [query, setQuery] = useState<string | null>(null);
  const current = items.find((p) => p.id === selected);
  const matches = query === null ? [] : searchPlaces(items, query).slice(0, 14);
  return (
    <div className="place-picker">
      <button
        type="button"
        className="trip-action"
        aria-expanded={query !== null}
        onClick={() => setQuery(query === null ? "" : null)}
      >
        <span>
          {name}
          <small className="block">
            {selected === "here"
              ? "My location"
              : current
                ? current.name +
                  " · " +
                  (current.building ? "Building" : "Stop")
                : "Choose a place"}
          </small>
        </span>
        <ChevronRight />
      </button>
      {query !== null && (
        <>
          <label className="search">
            <Search size={18} />
            <input
              type="search"
              autoFocus
              aria-label={"Search " + name.toLowerCase()}
              placeholder="Stop or building"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
          </label>
          <div className="picker-list">
            {allowHere && !query && (
              <button
                type="button"
                className="row"
                onClick={() => {
                  onPick("here");
                  setQuery(null);
                }}
              >
                My location
              </button>
            )}
            {matches.map((p) => (
              <button
                className="row"
                type="button"
                key={p.id}
                onClick={() => {
                  onPick(p.id);
                  setQuery(null);
                }}
              >
                <span>
                  {p.name}
                  <small className="block">
                    {p.area} · {p.building ? "Building" : "Stop"}
                  </small>
                </span>
              </button>
            ))}
            {!matches.length && <p>No matches</p>}
          </div>
        </>
      )}
    </div>
  );
}
export function ClassEditor({
  initial,
  items,
  location,
  onSave,
  onCancel,
}: {
  initial: Lesson;
  items: Place[];
  location?: string;
  onSave: (l: Lesson) => void;
  onCancel: () => void;
}) {
  const [value, setValue] = useState(initial);
  const [start, setStart] = useState(dateText(initial.start));
  const [end, setEnd] = useState(dateText(initial.end));
  const [time, setTime] = useState(timeText(initial.minute));
  const [error, setError] = useState("");
  const update = (next: Partial<Lesson>) => {
    setValue({ ...value, ...next });
    setError("");
  };
  function submit() {
    const l = {
      ...value,
      name: value.name.trim(),
      minute: parseMinute(time) ?? -1,
      start: asDay(start),
      end: asDay(end),
    };
    if (!l.name) return setError("Enter a class name.");
    if (
      (l.from !== "here" && !items.some((p) => p.id === l.from)) ||
      !items.some((p) => p.id === l.to) ||
      l.from === l.to
    )
      return setError("Choose a starting place and a different destination.");
    if (!validLesson(l))
      return setError(
        "Choose meeting days, a time and a date range of up to two years.",
      );
    if (!nextClass(l, Date.now() / 1000))
      return setError("Choose a future meeting in this date range.");
    onSave(l);
  }
  return (
    <form
      className="class-form"
      onSubmit={(e) => {
        e.preventDefault();
        submit();
      }}
    >
      <h2>{location !== undefined ? "Review class" : "Class details"}</h2>
      <label>
        Class name
        <input
          maxLength={80}
          placeholder="e.g. Linear Algebra"
          required
          value={value.name}
          onChange={(e) => update({ name: e.target.value })}
        />
      </label>
      <PlacePicker
        name="From"
        items={items}
        selected={value.from}
        allowHere
        onPick={(from) => update({ from })}
      />
      {value.from === "here" && (
        <small className="trip-note">
          Requires a current location fix when you open the app. No coordinates
          are saved.
        </small>
      )}
      {location !== undefined && (
        <p>
          Calendar location · {location || "No location listed"}. Confirm the
          destination below.
        </p>
      )}
      <PlacePicker
        name="Destination"
        items={items}
        selected={value.to}
        onPick={(to) => update({ to })}
      />
      <fieldset>
        <legend>Meeting days</legend>
        <div className="weekdays">
          {[1, 2, 3, 4, 5, 6, 0].map((i) => {
            const selected = value.days.includes(i);
            return (
              <button
                type="button"
                aria-pressed={selected}
                key={i}
                onClick={() =>
                  update({
                    days: selected
                      ? value.days.filter((d) => d !== i)
                      : [...value.days, i].sort(),
                  })
                }
              >
                {dayNames[i]}
              </button>
            );
          })}
        </div>
      </fieldset>
      <label>
        Class starts · Eastern
        <input
          type="time"
          value={time}
          required
          onChange={(e) => setTime(e.target.value)}
        />
      </label>
      <div className="date-pair">
        <label>
          From date
          <input
            required
            type="date"
            value={start}
            onChange={(e) => setStart(e.target.value)}
          />
        </label>
        <label>
          Through
          <input
            required
            type="date"
            min={start}
            value={end}
            onChange={(e) => setEnd(e.target.value)}
          />
        </label>
      </div>
      {value.skip.length > 0 && (
        <details>
          <summary>{value.skip.length} excluded dates</summary>
          <small>{value.skip.map(dateText).join(", ")}</small>
        </details>
      )}
      <label className="check-line">
        <input
          type="checkbox"
          checked={value.remind}
          onChange={(e) => update({ remind: e.target.checked })}
        />
        Remind me when it’s time to leave
      </label>
      <small className="trip-note">
        Plan to arrive 5 min early. Reminders work while this page is open and
        visible. You can also export a calendar reminder for the next trip.
      </small>
      {error && <p role="alert">{error}</p>}
      <div className="form-actions">
        <button type="button" onClick={onCancel}>
          Cancel
        </button>
        <button type="submit">Save class</button>
      </div>
    </form>
  );
}

export function ImportClasses({
  onReview,
}: {
  onReview: (c: Candidate) => void;
}) {
  const [data, setData] = useState<ReturnType<typeof calendarClasses>>();
  const [error, setError] = useState("");
  return (
    <div className="class-import">
      <label className="trip-action">
        <CalendarDays />
        Import calendar (.ics)
        <input
          type="file"
          accept=".ics,text/calendar"
          aria-label="Import calendar"
          onChange={async (e) => {
            const file = e.currentTarget.files?.[0];
            if (!file) return;
            e.currentTarget.value = "";
            setError("");
            setData(undefined);
            try {
              if (file.size > 1024 * 1024)
                throw Error("Choose an iCalendar file under 1 MB.");
              setData(calendarClasses(await file.text()));
            } catch (e) {
              setError(
                e instanceof Error ? e.message : "Could not read calendar.",
              );
            }
          }}
        />
      </label>
      <small className="trip-note">
        Read locally. Review a single class or a weekly series with an end date.
        Unsupported entries can be added manually.
      </small>
      {error && <p role="alert">{error}</p>}
      {data && (
        <>
          <p>
            {data.events.length} for review · {data.skipped} unsupported
          </p>
          {data.events.map((c, i) => (
            <button key={i} className="row" onClick={() => onReview(c)}>
              <span>
                {c.name}
                <small className="block">
                  {c.days.map((d) => dayNames[d]).join(" ")} ·{" "}
                  {timeText(c.minute)} ET · {c.location}
                </small>
              </span>
              <ChevronRight />
            </button>
          ))}
          <button className="trip-action" onClick={() => setData(undefined)}>
            Close import
          </button>
        </>
      )}
    </div>
  );
}
