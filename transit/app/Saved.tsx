"use client";
import { useState, useRef, type ReactNode } from "react";
import {
  Plus,
  ChevronRight,
  Star,
  Bookmark,
  CalendarPlus,
  ArrowUp,
  Download,
  Bell,
} from "lucide-react";
import { commute, upcoming, relevant, type Occurrence } from "../core/classes";
import { clock, dayLabel, dateText, timeText } from "../core/campusTime";
import { leaveFile, type Candidate } from "../core/calendar";
import { horizon } from "../core/journey";
import type { Pair, Lesson } from "../core/preferences";
import { routes, stops, type Route } from "./network";
import type { Request } from "./places";
import type { SavedState } from "./useSaved";
import { timing } from "./itinerary";
import { Line, Disruptions, lineNames, planLabel } from "./TripResults";
import { ClassEditor, newLesson, ImportClasses, dayNames } from "./ClassEditor";
import { usePlanner } from "./usePlanner";
import { useAdvice, type Session, type Source } from "./advice";

type Tab = "Favorites" | "Classes" | "Alerts";
type Props = {
  source: Source;
  saved: SavedState;
  from: string;
  draft?: Request;
  initial: Tab;
  onTrip: (t: Request) => void;
  onRoute: (r: Route) => void;
  onStop: (i: number) => void;
  onSearch: () => void;
  failed: boolean;
  retry: () => void;
};
function Action({
  children,
  label,
  onClick,
}: {
  children: ReactNode;
  label: string;
  onClick: () => void;
}) {
  return (
    <button className="icon-action" aria-label={label} onClick={onClick}>
      {children}
    </button>
  );
}
function Recommendation({
  event,
  pair,
  source,
  session,
  label,
  onTrip,
}: {
  event?: Occurrence;
  pair: Pair;
  source: Source;
  session: Session;
  label: string;
  onTrip: Props["onTrip"];
}) {
  const { plan, status } = useAdvice(source, pair, session, event?.deadline);
  const { now } = session;
  function download() {
    if (!plan || !event) return;
    const calendar = leaveFile(event, plan.leave, now);
    const url = URL.createObjectURL(
      new Blob([calendar], { type: "text/calendar;charset=utf-8" }),
    );
    const a = document.createElement("a");
    a.href = url;
    a.download = "rulive-leave.ics";
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 30000);
  }
  const name = (id: string) =>
    id === "here"
      ? "My location"
      : (source.items.find((p) => p.id === id)?.name ?? "Place unavailable");
  return (
    <section className="advice">
      <h3>
        {label}
        {event && " · " + dayLabel(event.at) + " at " + clock(event.at)}
      </h3>
      <button
        className="row"
        onClick={() =>
          onTrip({
            from: pair.from,
            to: pair.to,
            timing:
              event && event.deadline > now
                ? timing(event.deadline, "arrive")
                : undefined,
          })
        }
      >
        <span>
          {event && <b className="block">{event.lesson.name}</b>}
          {name(pair.from)} → {name(pair.to)}
          {plan && (
            <b className="block">
              {lineNames(plan)} · {planLabel(plan, now)}
            </b>
          )}
          <small className="block">
            {session.failed ? "Timetable unavailable" : status}
          </small>
        </span>
        <ChevronRight />
      </button>
      {event && plan && (
        <>
          <button className="trip-action" onClick={download}>
            <Download size={17} />
            Export leave reminder (.ics)
          </button>
          <small className="trip-note">
            One calendar event for this departure. Its time won’t change with
            the buses.
          </small>
        </>
      )}
    </section>
  );
}
function AlertSettings({
  saved,
  session,
}: {
  saved: SavedState;
  session: Session;
}) {
  const { value, save } = saved;
  const { table, feed, now } = session;
  const [info, setInfo] = useState("");
  const changes =
    table && feed ? table.service(now, now + horizon, now, feed).changes : [];
  const watching = relevant(changes, value.stars, stops);
  const supported =
    typeof Notification !== "undefined" &&
    typeof Notification.requestPermission === "function";
  async function enable() {
    if (value.notify) {
      save({ notify: false });
      setInfo("");
      return;
    }
    if (!supported) return;
    try {
      if ((await Notification.requestPermission()) === "granted") {
        save({ notify: true });
        setInfo("");
      } else setInfo("Browser permission is off. In-app reminders still work.");
    } catch {
      setInfo(
        "Notifications are unavailable here. In-app reminders still work.",
      );
    }
  }
  return (
    <>
      <h3>Service updates</h3>
      {feed && table ? (
        <>
          {changes.length ? (
            <Disruptions
              changes={[
                ...watching,
                ...changes.filter((n) => !watching.includes(n)),
              ]}
            />
          ) : (
            <p>
              No cancellations or skipped stops reported for the next three
              hours.
            </p>
          )}
        </>
      ) : (
        <p>Service updates unavailable</p>
      )}
      <small className="trip-note">
        Based on current TripShot trip updates. Detours and other notices may be
        missing.{" "}
        <a
          href="https://rutgers.tripshot.com/"
          target="_blank"
          rel="noreferrer"
        >
          Check TripShot
        </a>
      </small>
      <label className="check-line">
        <input
          type="checkbox"
          checked={value.changes}
          onChange={(e) => save({ changes: e.currentTarget.checked })}
        />
        Alert me about favorite routes and stops
      </label>
      {!value.stars.some((id) => /^[rs]:/.test(id)) && (
        <small className="trip-note">
          Star a stop or route in Search to choose what to watch.
        </small>
      )}
      <h3>Delivery</h3>
      <p>
        Reminders appear on the map while this page is visible. Set leave
        reminders on each class.
      </p>
      {supported || value.notify ? (
        <button className="trip-action" onClick={enable}>
          <Bell />
          {value.notify
            ? "Turn off browser notifications"
            : "Also show browser notifications"}
        </button>
      ) : (
        <p>
          Browser notifications are unavailable here. Try a calendar export for
          class.
        </p>
      )}
      {info && <p role="status">{info}</p>}
    </>
  );
}

export default function Saved({
  source,
  saved,
  from,
  draft,
  initial,
  onTrip,
  onRoute,
  onStop,
  onSearch,
  failed,
  retry,
}: Props) {
  const { items } = source;
  const { value, save } = saved;
  const [tab, setTab] = useState<Tab>(draft ? "Classes" : initial);
  const [editor, setEditor] = useState<
    { initial: Lesson; location?: string } | undefined
  >(() => (draft ? { initial: newLesson(draft) } : undefined));
  const [error, setError] = useState("");
  const [remove, setRemove] = useState("");
  const top = useRef<HTMLDivElement>(null);
  const session = usePlanner(
    !editor &&
      (tab === "Alerts" || !!value.classes.length || !!value.trips.length),
  );
  const { now } = session;
  const schedule = upcoming(value.classes, now);
  const event = schedule[0],
    regular = commute(value.trips, now);
  const name = (id: string) =>
    id === "here"
      ? "My location"
      : (items.find((p) => p.id === id)?.name ?? "Place unavailable");
  const atTop = () => {
    top.current?.closest(".sheet")?.scrollTo(0, 0);
    setRemove("");
    setError("");
  };
  function openClass(initial: Lesson, location?: string) {
    atTop();
    setEditor({ initial, location });
  }
  function review(entry: Candidate) {
    const named = items.filter(
      (p) =>
        p.building &&
        entry.location.toLowerCase().includes(p.building.name.toLowerCase()),
    );
    const to = named.length === 1 ? named[0].id : "";
    openClass(newLesson({ from, to }, entry), entry.location);
  }
  function saveClass(c: Lesson) {
    const others = value.classes.filter((l) => l.id !== c.id);
    if (others.length >= 100) {
      setError("Remove a class before adding another.");
      return;
    }
    if (
      others.some(
        (x) =>
          x.name === c.name &&
          x.minute === c.minute &&
          x.to === c.to &&
          x.start === c.start &&
          x.days.join() === c.days.join(),
      )
    ) {
      setError("This class is already saved.");
      return;
    }
    save({ classes: [c, ...others] });
    atTop();
    setEditor(undefined);
  }
  function pick(id: string) {
    const route = routes.find((r) => "r:" + r.id === id);
    const p = items.find((p) => p.id === id);
    if (route) onRoute(route);
    else if (p?.stop !== undefined) onStop(p.stop);
    else if (p) onTrip({ from, to: p.id });
  }
  return (
    <div className="journey saved-panel" ref={top}>
      <h1>Saved</h1>
      {saved.temporary && (
        <p role="status">
          Storage is unavailable. Changes last only in this tab.
        </p>
      )}
      {failed && (
        <button className="trip-action" onClick={retry}>
          Walking map unavailable · Retry
        </button>
      )}
      {!editor && (
        <div className="time-mode">
          {(["Favorites", "Classes", "Alerts"] as const).map((t) => (
            <button
              key={t}
              aria-pressed={tab === t}
              onClick={() => {
                atTop();
                setTab(t);
              }}
            >
              {t}
            </button>
          ))}
        </div>
      )}
      {session.failed && !editor && (
        <button className="trip-action" onClick={session.retry}>
          Timetable unavailable · Retry
        </button>
      )}
      {error && <p role="alert">{error}</p>}
      {editor && (
        <ClassEditor
          {...editor}
          items={items}
          onSave={saveClass}
          onCancel={() => {
            setEditor(undefined);
            atTop();
          }}
        />
      )}
      {!editor && tab === "Favorites" && (
        <>
          {event && event.at - now <= horizon && (
            <Recommendation
              label="Next class"
              event={event}
              pair={event.lesson}
              {...{ source, session, onTrip }}
            />
          )}
          {regular && (
            <Recommendation
              label={regular.label}
              pair={regular.pair}
              {...{ source, session, onTrip }}
            />
          )}
          <h3>Stops, routes and buildings</h3>
          {value.stars.map((id) => {
            const r = routes.find((r) => "r:" + r.id === id);
            const p = items.find((p) => p.id === id);
            return (
              <div key={id} className="savable">
                <button
                  className="row"
                  disabled={!p && !r}
                  onClick={() => pick(id)}
                >
                  {r && <Line id={r.id} />}
                  <span>
                    {r?.title ?? name(id)}
                    {p && (
                      <small className="block">
                        {p.area} · {p.building ? "Building" : "Stop"}
                      </small>
                    )}
                  </span>
                  <ChevronRight />
                </button>
                <Action
                  label={"Unsave " + (r?.id ?? name(id))}
                  onClick={() => saved.toggle(id)}
                >
                  <Star size={19} fill="currentColor" />
                </Action>
              </div>
            );
          })}
          {!value.stars.length && (
            <p>
              Tap the star beside a place or route in Search to keep it here.
            </p>
          )}
          <button className="trip-action" onClick={onSearch}>
            <Plus />
            Find a favorite
          </button>
          <h3>Trips</h3>
          {!!value.trips.length ? (
            <small className="trip-note">
              The first trip is your morning suggestion. After noon, you’ll see
              its return route when both places are fixed.
            </small>
          ) : (
            <p>Choose two places in Directions and tap Save trip.</p>
          )}
          {value.trips.map((pair, i) => (
            <div className="savable" key={pair.from + "|" + pair.to}>
              <button className="row" onClick={() => onTrip(pair)}>
                <span>
                  {name(pair.from)} → {name(pair.to)}
                </span>
                <ChevronRight />
              </button>
              {i > 0 && (
                <Action
                  label={"Make first trip to " + name(pair.to)}
                  onClick={() =>
                    save({
                      trips: [pair, ...value.trips.filter((t) => t !== pair)],
                    })
                  }
                >
                  <ArrowUp size={18} />
                </Action>
              )}
              <Action
                label={"Unsave trip to " + name(pair.to)}
                onClick={() => saved.trip(pair)}
              >
                <Bookmark size={18} fill="currentColor" />
              </Action>
            </div>
          ))}
        </>
      )}
      {tab === "Classes" && (
        <div hidden={!!editor}>
          {event && (
            <Recommendation
              label="Next class"
              event={event}
              pair={event.lesson}
              {...{ source, session, onTrip }}
            />
          )}
          <button
            className="trip-action"
            onClick={() => openClass(newLesson({ from, to: "" }))}
          >
            <CalendarPlus />
            Add class
          </button>
          <ImportClasses onReview={review} />
          {!!value.classes.length && <h3>Class schedule · Eastern</h3>}
          {value.classes.map((l) => (
            <div className="lesson" key={l.id}>
              <button className="row" onClick={() => openClass(l)}>
                <span>
                  {l.name}
                  <small className="block">
                    {l.days.map((i) => dayNames[i]).join(" ")} ·{" "}
                    {timeText(l.minute)} · {name(l.to)}
                  </small>
                  <small className="block">
                    {dateText(l.start)} – {dateText(l.end)}
                    {l.remind ? " · Reminder on" : ""}
                  </small>
                </span>
                <ChevronRight />
              </button>
              <div className="lesson-buttons">
                <button
                  onClick={() => {
                    const next = schedule.find((e) => e.lesson === l);
                    onTrip({
                      from: l.from,
                      to: l.to,
                      timing:
                        next && next.deadline > now
                          ? timing(next.deadline, "arrive")
                          : undefined,
                    });
                  }}
                >
                  Directions
                </button>
                <button
                  onClick={() => {
                    if (remove !== l.id) {
                      setRemove(l.id);
                      return;
                    }
                    save({
                      classes: value.classes.filter((c) => c.id !== l.id),
                    });
                    setRemove("");
                  }}
                >
                  {remove === l.id ? "Confirm removal" : "Remove class"}
                </button>
                {remove === l.id && (
                  <button onClick={() => setRemove("")}>Cancel</button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
      {tab === "Alerts" && !editor && <AlertSettings {...{ saved, session }} />}
      {!editor && (
        <small className="trip-note">
          Saved on this device only. Your location and calendar file stay
          private.
        </small>
      )}
    </div>
  );
}
