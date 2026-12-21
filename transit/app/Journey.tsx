"use client";
import { useMemo, useState } from "react";
import {
  ArrowUpDown,
  ChevronRight,
  Footprints,
  Map as MapIcon,
  MapPin,
  Navigation,
  Search,
} from "lucide-react";
import type { Fix, WalkRouter } from "../core/walking";
import {
  originFor,
  searchPlaces,
  walkDetails,
  walkingTime,
  type Place,
  type Preview,
  type Request,
} from "./places";

type Props = {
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
    request.to ? null : "to",
  );
  const [query, setQuery] = useState("");
  const place = (id: string) => items.find((p) => p.id === id);
  const target = place(request.to);
  const start = originFor(request, items, fix);
  const origin = place(request.from);
  const walk = useMemo(() => {
    if (!router || !start || !target?.anchor) return;
    return router.paths(start, [target.anchor]).get(target.anchor.node);
  }, [router, start, target]);
  function choose(id: string) {
    if (!edit) return;
    onChange({ ...request, [edit]: id });
    setEdit(edit === "from" && !request.to ? "to" : null);
    setQuery("");
  }
  const results = edit ? searchPlaces(items, query) : [];
  const label = (id: string) =>
    id === "here" ? "My location" : (place(id)?.name ?? "Choose a place");
  const heading = (
    <>
      <h1>Directions</h1>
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
              {label(request[k])}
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
      ) : request.from === request.to ? (
        <p>Choose two different places.</p>
      ) : (
        target &&
        router && (
          <section aria-label="Walking directions">
            {walk ? (
              <>
                <h2>
                  <Footprints size={20} />
                  Walk · {walkingTime(walk.seconds)}
                  <small>{walkDetails(walk)}</small>
                </h2>
                {walk.points.length > 1 ? (
                  <button
                    className="row"
                    onClick={() =>
                      onMap({
                        title: "Walk to " + target.name,
                        detail:
                          walkingTime(walk.seconds) + " · " + walkDetails(walk),
                        legs: [{ path: walk.points }],
                      })
                    }
                  >
                    <MapIcon />
                    <span>Show walking route</span>
                    <ChevronRight />
                  </button>
                ) : (
                  <p>Both places use the same path point.</p>
                )}
                <p>
                  Estimated on mapped paths.{" "}
                  {walk.startGap > 0 && "Start gap ~" + walk.startGap + " m. "}
                  {walk.endGap > 0 && "End gap ~" + walk.endGap + " m. "}
                  {(target.building && !target.building.entrance) ||
                  (origin?.building && !origin.building.entrance)
                    ? "Building access is approximate. "
                    : ""}
                  {target.stop !== undefined || origin?.stop !== undefined
                    ? "Check the boarding side. "
                    : ""}
                  Allow time for crossings.
                </p>
              </>
            ) : (
              <p role="status">
                {request.from === "here"
                  ? "No mapped walk from this location. Try a nearby stop or a more precise GPS fix."
                  : "No connected walking path for these places."}
              </p>
            )}
          </section>
        )
      )}
    </div>
  );
}
