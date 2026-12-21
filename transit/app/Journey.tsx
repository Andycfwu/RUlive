"use client";
import { useMemo, useState } from "react";
import {
  ArrowUpDown,
  Bookmark,
  CalendarPlus,
  ChevronRight,
  MapPin,
  Navigation,
  Search,
} from "lucide-react";
import type { Fix, WalkRouter } from "../core/walking";
import {
  originFor,
  searchPlaces,
  type Place,
  type Preview,
  type Request,
} from "./places";

import { connect, horizon } from "../core/journey";
import { dateText, eastern } from "../core/campusTime";
import { usePlanner } from "./usePlanner";
import { interval, timing } from "./itinerary";
import { stops } from "./network";
import { CatchResults, TripResults, Disruptions } from "./TripResults";

import type { SavedState } from "./useSaved";
import { sameTrip } from "../core/preferences";
type Props = {
  saved: SavedState;
  onClass: () => void;
  request: Request;
  items: Place[];
  fix: Fix | null;
  router?: WalkRouter;
  failed: boolean;
  retry: () => void;
  onChange: (request: Request) => void;
  onMap: (trip: Preview) => void;
};
export default function Journey({
  saved,
  onClass,
  request,
  items,
  fix,
  router,
  failed,
  retry,
  onChange,
  onMap,
}: Props) {
  const [edit, setEdit] = useState<"from" | "to" | null>(
    request.to || request.catchAt ? null : "to",
  );
  const [query, setQuery] = useState("");
  const place = (id: string) => items.find((p) => p.id === id);
  const target = place(request.to);
  const origin = place(request.from);
  function choose(id: string) {
    if (!edit) return;
    onChange({
      ...request,
      [edit]: id,
      catchAt: edit === "to" ? undefined : request.catchAt,
    });
    setEdit(edit === "from" && !request.to && !request.catchAt ? "to" : null);
    setQuery("");
  }
  const results = edit ? searchPlaces(items, query) : [];
  const label = (id: string) =>
    id === "here" ? "My location" : (place(id)?.name ?? "Choose a place");
  const bookmarked = saved.value.trips.some((p) => sameTrip(p, request));
  const heading = (
    <>
      <h1>{request.catchAt ? "Can I catch it?" : "Directions"}</h1>
      <div className="endpoints">
        {(["from", "to"] as const).map((k) => (
          <button
            key={k}
            className="endpoint"
            aria-label={(k === "from" ? "From " : "To ") + label(request[k])}
            onClick={() => {
              setEdit(edit === k ? null : k);
              setQuery("");
            }}
          >
            {k === "from" ? <Navigation size={17} /> : <MapPin size={17} />}
            <span className="truncate">
              <small>{k === "from" ? "From" : "To"}</small>
              {request.catchAt && k === "to"
                ? "Choose final destination"
                : label(request[k])}
            </span>
          </button>
        ))}
        {request.from !== "here" && request.to && (
          <button
            className="swap"
            aria-label="Swap endpoints"
            onClick={() => {
              onChange({ ...request, from: request.to, to: request.from });
              setEdit(null);
            }}
          >
            <ArrowUpDown size={18} />
          </button>
        )}
      </div>
    </>
  );
  return (
    <div className="journey">
      {heading}
      {!edit && target && request.from !== request.to && (
        <>
          <div className="save-options">
            <button
              aria-pressed={bookmarked}
              disabled={!bookmarked && saved.value.trips.length >= 100}
              onClick={() => saved.trip(request)}
            >
              <Bookmark size={17} fill={bookmarked ? "currentColor" : "none"} />
              {bookmarked ? "Trip saved" : "Save trip"}
            </button>
            <button onClick={onClass}>
              <CalendarPlus size={17} />
              Add class
            </button>
          </div>
          {saved.temporary && (
            <p role="status">Changes last only in this tab.</p>
          )}
        </>
      )}
      {failed && (
        <button className="trip-action" onClick={retry}>
          Walking map unavailable · Retry
        </button>
      )}
      {!router && !failed && <p role="status">Loading walking map…</p>}
      {edit ? (
        <div>
          <label className="search">
            <Search size={18} />
            <input
              key={edit}
              type="search"
              autoFocus
              placeholder="Stop, building or campus"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
          </label>
          {edit === "from" && fix && (
            <button className="row" onClick={() => choose("here")}>
              <Navigation />
              My location
            </button>
          )}
          {results.slice(0, 40).map((p) => (
            <button key={p.id} className="row" onClick={() => choose(p.id)}>
              <span>
                {p.name}
                <small className="block">
                  {p.area} ·{" "}
                  {p.building
                    ? "Building" + (p.number ? " " + p.number : "")
                    : "Stop"}
                </small>
              </span>
              <ChevronRight />
            </button>
          ))}
          {!results.length && <p>No matching places</p>}
          {results.length > 40 && (
            <small>Keep typing to narrow {results.length} places.</small>
          )}
        </div>
      ) : request.from === "here" && !fix ? (
        <p>Use the location arrow or choose a starting place.</p>
      ) : router &&
        ((!target && !request.catchAt) ||
          (!origin && request.from !== "here")) ? (
        <p>Choose a starting place and destination from the current map.</p>
      ) : request.from === request.to ? (
        <p>Choose two different places.</p>
      ) : (
        (target || request.catchAt) &&
        (origin || request.from === "here") &&
        (router || failed) && (
          <Options
            {...{
              request,
              items,
              router,
              fix,
              onMap,
              onChange,
              target,
              origin,
            }}
          />
        )
      )}
    </div>
  );
}
function Options({
  request,
  items,
  router,
  fix,
  onChange,
  onMap,
  target,
  origin,
}: Omit<Props, "failed" | "retry" | "saved" | "onClass"> & {
  target?: Place;
  origin?: Place;
}) {
  const { now, feed, table, failed, retry } = usePlanner(true);
  const { catchAt, timing: when } = request;
  const range = interval(now, when);
  const anchor = originFor(request, items, fix);
  const paths = useMemo(
    () =>
      connect(
        router,
        stops.map((s) => router?.platform(s)),
        { stop: origin?.stop, anchor },
        target,
      ),
    [router, origin, anchor, target],
  );
  const service = useMemo(
    () =>
      table && range
        ? table.service(range.start, range.end, now, feed)
        : { runs: [], changes: [], fresh: false, covered: false },
    [table, range?.start, range?.end, now, feed],
  );
  const changes = service.changes.filter(
    (n) =>
      (!catchAt?.route || n.route === catchAt.route) &&
      (n.stops.some((i) => paths.inbound.has(i) || paths.outbound.has(i)) ||
        n.stops.includes(catchAt?.stop ?? -1)),
  );
  return (
    <>
      {!catchAt && (
        <div className="when">
          <div className="time-mode">
            {(["now", "depart", "arrive"] as const).map((mode, i) => (
              <button
                key={mode}
                aria-pressed={mode === (when?.mode ?? "now")}
                onClick={() =>
                  onChange({
                    ...request,
                    timing:
                      mode === "now"
                        ? undefined
                        : when
                          ? { ...when, mode }
                          : timing(
                              now + (mode === "arrive" ? 3600 : 600),
                              mode,
                            ),
                  })
                }
              >
                {["Leave now", "Depart at", "Arrive by"][i]}
              </button>
            ))}
          </div>
          {when && (
            <div className="time-entry">
              <input
                type="date"
                aria-label="Trip date in New Jersey"
                value={when.date}
                min={dateText(eastern(now).day)}
                onChange={(e) =>
                  onChange({
                    ...request,
                    timing: { ...when, date: e.currentTarget.value },
                  })
                }
              />
              <input
                type="time"
                aria-label="Trip time in New Jersey"
                value={when.time}
                onChange={(e) =>
                  onChange({
                    ...request,
                    timing: { ...when, time: e.currentTarget.value },
                  })
                }
              />
            </div>
          )}
        </div>
      )}
      {!range ? (
        <p role="status">Choose a future date and time in New Jersey.</p>
      ) : (
        <>
          {failed ? (
            <button className="trip-action" onClick={retry}>
              Timetable unavailable · Retry
            </button>
          ) : !table ? (
            <p role="status">Checking bus options…</p>
          ) : (
            <small className="trip-note">
              {!service.covered
                ? "Outside this timetable"
                : !service.fresh || range.start > now + 5400
                  ? "Schedule only"
                  : "TripShot updates where available"}{" "}
              · Eastern time
            </small>
          )}
          <Disruptions changes={changes} />
          {catchAt
            ? table && (
                <CatchResults
                  {...{ service, paths, now, onMap }}
                  choice={catchAt}
                />
              )
            : target &&
              (paths.direct || table || failed) && (
                <TripResults
                  {...{ service, paths, now, onMap, origin, target }}
                  when={!!when}
                  {...range}
                />
              )}
          {request.from === "here" && !paths.inbound.size && !paths.direct && (
            <p>
              No nearby path from this location. Choose a starting stop or
              building, or try a more precise location fix.
            </p>
          )}
          {table && (
            <small className="trip-note">
              Up to {horizon / 3600} hours of service · Estimates may change
            </small>
          )}
        </>
      )}
    </>
  );
}
