import { useMemo, type CSSProperties } from "react";
import { ChevronRight, Footprints, Map as MapIcon } from "lucide-react";
import type { Walk } from "../core/walking";
import { walkingCues } from "../core/directions";
import { clock, dayLabel, eastern } from "../core/campusTime";
import {
  boardingBuffer,
  departures,
  journeys,
  type Approach,
  type Connections,
  type Leg,
  type Plan,
  type Departure,
} from "../core/journey";
import type { Service, Change } from "../core/timetable";
import { stops } from "./network";
import { routeOf, ridePath, routePreview } from "./itinerary";
import {
  walkDetails,
  walkingTime,
  type Place,
  type Preview,
  type Request,
} from "./places";

type Show = (trip: Preview) => void;
export function Line({ id }: { id: string }) {
  return (
    <b
      className="badge"
      style={{ "--route": routeOf(id).color } as CSSProperties}
    >
      {id}
    </b>
  );
}
function MapButton({
  preview,
  onMap,
  walk = false,
}: {
  preview: Preview;
  onMap: Show;
  walk?: boolean;
}) {
  return (
    <button className="row map-button" onClick={() => onMap(preview)}>
      <MapIcon />
      <span>{walk ? "Show walking route" : "Show trip on map"}</span>
      <ChevronRight />
    </button>
  );
}
function Steps({ walk }: { walk: Walk }) {
  const cues = useMemo(() => walkingCues(walk), [walk]);
  if (!cues.length) return null;
  return (
    <details className="walk-list">
      <summary>
        Walking directions · {cues.length}{" "}
        {cues.length === 1 ? "step" : "steps"}
      </summary>
      <ol>
        {cues.map((c, i) => (
          <li key={i}>
            <span>{c.action}</span>
            <small>{c.metres} m</small>
          </li>
        ))}
      </ol>
      <small>
        {gapText(walk)} Approximate turns on mapped paths. Check posted signs
        and crossings.
      </small>
    </details>
  );
}
function alternative(w: Walk) {
  if (!w.alternateStart && !w.alternateEnd) return "";
  return (
    (w.alternateStart && w.alternateEnd
      ? "Both ends use alternate paths"
      : w.alternateStart
        ? "Start on an alternate path"
        : "Finish on an alternate path") +
    " near the building. Check the entrance."
  );
}
function gapText(w: Walk) {
  return [
    w.startGap ? "Start gap ~" + w.startGap + " m." : "",
    w.endGap ? "End gap ~" + w.endGap + " m." : "",
  ]
    .filter(Boolean)
    .join(" ");
}
function FootLeg({ link, to }: { link: Approach; to: string }) {
  const w = link.walk;
  if (!w || (link.seconds === 0 && !alternative(w))) return null;
  return (
    <div className="trip-leg">
      <Footprints size={18} />
      <div>
        Walk to {to}
        <small className="block">
          {walkingTime(w.seconds)} · {walkDetails(w)}
          {alternative(w) && <span className="block">{alternative(w)}</span>}
          {w.startGap + w.endGap > 10 && (
            <span className="block">{gapText(w)}</span>
          )}
        </small>
        <Steps walk={w} />
      </div>
    </div>
  );
}
function RideLeg({ leg, previous }: { leg: Leg; previous?: Leg }) {
  const { run, from, to } = leg,
    line = ridePath(leg);
  const stop = stops[from.stop];
  const threshold = 30;
  return (
    <div className="trip-leg">
      <Line id={run.route} />
      <div>
        {previous && (
          <small className="block">
            {previous.run.route === run.route
              ? "Separate " + run.route + " trip · Confirm with the driver"
              : "Change buses here"}{" "}
            · {Math.floor((from.board - previous.to.arrival) / 60)} min
            connection
          </small>
        )}
        <b>{stop.name}</b>
        <small className="block">
          {clock(from.board)} ·{" "}
          {from.basis === "predicted"
            ? "TripShot arrival"
            : "Scheduled boarding"}
        </small>
        <span className="block">Get off at {stops[to.stop].name}</span>
        <small className="block">
          {clock(to.arrival)} ·{" "}
          {to.basis === "predicted"
            ? "TripShot arrival"
            : to.basis === "estimated"
              ? "Estimated with delay"
              : "Scheduled arrival"}
        </small>
        {line && line.startGap > threshold && (
          <small className="block">
            Route line is about {Math.round(line.startGap)} m from this boarding
            stop.
          </small>
        )}
        {line && line.endGap > threshold && (
          <small className="block">
            Route line is about {Math.round(line.endGap)} m from this drop-off.
          </small>
        )}
        {routeOf(run.route).shuttle && (
          <small className="block">
            Special shuttle · Check eligibility before boarding
          </small>
        )}
      </div>
    </div>
  );
}
export function lineNames(p: Plan) {
  return p.legs.length ? p.legs.map((l) => l.run.route).join(" → ") : "Walk";
}
export function planLabel(plan: Plan, now: number) {
  const day = eastern(now).day;
  const dayTime = (t: number) =>
    (eastern(t).day !== day ? dayLabel(t) + " " : "") + clock(t);
  return "Leave " + dayTime(plan.leave) + " · Arrive " + dayTime(plan.arrive);
}
function RideCard({
  plan,
  target,
  now,
  onMap,
  recommended,
}: {
  plan: Plan;
  target: Place;
  now: number;
  onMap: Show;
  recommended: boolean;
}) {
  const summary = planLabel(plan, now);
  const preview = useMemo(
    () =>
      routePreview(
        plan,
        lineNames(plan) + " to " + target.name,
        "Board at " + stops[plan.legs[0].from.stop].name,
      ),
    [plan, target],
  );
  return (
    <article
      className="ride-card"
      aria-label={lineNames(plan) + " to " + target.name}
    >
      <h2>
        {plan.legs.map((l, i) => (
          <Line key={i} id={l.run.route} />
        ))}
        {plan.legs.length === 2 ? "1 transfer" : "Direct"}
        <small>{walkingTime(plan.arrive - plan.leave)} total</small>
      </h2>
      <strong className="trip-clock">{summary}</strong>
      {preview ? (
        <MapButton preview={preview} onMap={onMap} />
      ) : (
        <p>Route shape unavailable</p>
      )}
      <FootLeg link={plan.before} to={stops[plan.legs[0].from.stop].name} />
      {plan.legs.map((leg, i) => (
        <RideLeg key={i} leg={leg} previous={plan.legs[i - 1]} />
      ))}
      <FootLeg link={plan.after} to={target.name} />
      {recommended && (
        <small className="trip-note">
          Includes 1 min before boarding
          {plan.legs.length > 1 ? " and at least 2 min to change buses" : ""}.
          Check the boarding side and allow time for crossings.
        </small>
      )}
    </article>
  );
}
function WalkCard({
  plan,
  target,
  origin,
  onMap,
  when,
  now,
}: {
  plan: Plan;
  target: Place;
  origin?: Place;
  onMap: Show;
  when: boolean;
  now: number;
}) {
  const walk = plan.before.walk!;
  const preview = routePreview(
    plan,
    "Walk to " + target.name,
    walkingTime(walk.seconds) + " · " + walkDetails(walk),
  );
  return (
    <section aria-label="Walking directions" className="ride-card">
      <h2>
        <Footprints size={20} />
        Walk · {walkingTime(walk.seconds)}
        <small>{walkDetails(walk)}</small>
      </h2>
      {when && <strong className="trip-clock">{planLabel(plan, now)}</strong>}
      {preview ? (
        <MapButton preview={preview} onMap={onMap} walk />
      ) : (
        <p>Both places use the same path point.</p>
      )}
      <Steps walk={walk} />
      <p>
        Estimated on mapped paths. {alternative(walk)} {gapText(walk)}{" "}
        {(target.building && !target.building.entrance) ||
        (origin?.building && !origin.building.entrance)
          ? "Building access is approximate. "
          : ""}
        {target.stop !== undefined || origin?.stop !== undefined
          ? "Check the boarding side. "
          : ""}
        Allow time for crossings.
      </p>
    </section>
  );
}
export function changeText(n: Change) {
  return (
    n.route +
    " · " +
    clock(n.when) +
    " · " +
    (n.kind === "canceled"
      ? "Trip canceled"
      : "Skipping " + stops[n.stops[0]].name)
  );
}
export function Disruptions({ changes }: { changes: Change[] }) {
  if (!changes.length) return null;
  return (
    <div className="trip-changes" role="status">
      <b>TripShot service changes</b>
      {changes.slice(0, 4).map((n, i) => (
        <small key={i} className="block">
          {changeText(n)}
        </small>
      ))}
      {changes.length > 4 && <small>+{changes.length - 4} more changes</small>}
    </div>
  );
}
function DepartureRow({ d, label }: { d: Departure; label: string }) {
  const good = d.slack >= boardingBuffer;
  return (
    <div className="catch-row">
      <div>
        <b>
          {label} · {clock(d.call.board)}
        </b>
        <small className="block">
          {d.call.basis === "predicted"
            ? "TripShot arrival"
            : "Scheduled boarding"}
        </small>
      </div>
      <span className={good ? "catch-ok" : "catch-tight"}>
        {d.slack < 0
          ? "Too soon"
          : good
            ? Math.floor(d.slack / 60) + " min spare"
            : "Tight"}
      </span>
    </div>
  );
}
export function CatchResults({
  service,
  paths,
  now,
  choice,
  onMap,
}: {
  service: Service;
  paths: Connections;
  now: number;
  choice: NonNullable<Request["catchAt"]>;
  onMap: Show;
}) {
  const options = departures(
    service,
    paths.inbound,
    now,
    choice.route,
    choice.stop,
  );
  const primary = options.some((x) => x.next.call.stop === choice.stop);
  return (
    <section aria-label="Departure comparison">
      {!paths.inbound.has(choice.stop) ? (
        <p>
          There’s no mapped walk to {stops[choice.stop].name} within 15 minutes.
          Try a different starting point.
        </p>
      ) : (
        !primary && <p>No upcoming boarding here within three hours.</p>
      )}
      {options.slice(0, 6).map(({ next, feasible }) => {
        const w = next.access.walk;
        const name = stops[next.call.stop].name;
        return (
          <article key={next.run.route + next.call.stop} className="ride-card">
            <h2>
              <Line id={next.run.route} />
              {name}
            </h2>
            <small>
              {w
                ? walkingTime(w.seconds) +
                  " walk · " +
                  walkDetails(w) +
                  (w.startGap + w.endGap > 10 ? " · " + gapText(w) : "")
                : "From this stop"}
            </small>
            {w && alternative(w) && (
              <small className="block">{alternative(w)}</small>
            )}
            <DepartureRow d={next} label="Next" />
            {feasible && feasible !== next && (
              <DepartureRow d={feasible} label="Later" />
            )}
            {!feasible && (
              <small>No later option with a full minute to spare.</small>
            )}
            {w && w.points.length > 1 && (
              <MapButton
                onMap={onMap}
                walk
                preview={{
                  title: "Walk to " + name,
                  detail: walkingTime(w.seconds) + " · " + walkDetails(w),
                  legs: [{ path: w.points }],
                }}
              />
            )}
          </article>
        );
      })}
      <p>
        Time spare subtracts the walk and an allowance for unmapped gaps. Aim
        for at least one minute. Boarding and signal waits can vary.
      </p>
    </section>
  );
}
export function TripResults({
  service,
  paths,
  start,
  end,
  arriveBy,
  now,
  target,
  origin,
  onMap,
  when,
}: {
  service: Service;
  paths: Connections;
  start: number;
  end: number;
  arriveBy: boolean;
  now: number;
  target: Place;
  origin?: Place;
  onMap: Show;
  when: boolean;
}) {
  const { walk, rides, best } = useMemo(
    () => journeys(service, paths, start, end, arriveBy),
    [service, paths, start, end, arriveBy],
  );
  if (!best)
    return (
      <p role="status">
        {arriveBy
          ? "No mapped trip arrives in time. Try a later arrival."
          : "No connected walk or bus trip found in the next three hours. Try another place or time."}
      </p>
    );
  const showWalk = walk && (
    <WalkCard plan={walk} {...{ origin, target, onMap, when, now }} />
  );
  return (
    <div className="trip-results">
      <h3>{arriveBy ? "Latest start" : "Earliest arrival"}</h3>
      {paths.nearbyGap && (
        <small className="trip-note">
          These places are close, but the map has no continuous walking route
          between them. A shorter walk may exist.
        </small>
      )}
      {walk === best && showWalk}
      {rides.map((plan, i) => (
        <div
          key={plan.legs.map((l) => l.run.id + "/" + l.from.order).join("+")}
        >
          {((i === 0 && walk === best) || (i === 1 && walk !== best)) && (
            <h3>Other options</h3>
          )}
          <RideCard
            plan={plan}
            recommended={plan === best}
            {...{ target, now, onMap }}
          />
        </div>
      ))}
      {walk !== best && showWalk}
      {rides.length > 0 && (
        <p>
          Walking times are estimates. Access to buildings and platforms may
          differ from the map.
        </p>
      )}
    </div>
  );
}
