"use client";
import {
  useEffect,
  useMemo,
  useRef,
  useState,
  type CSSProperties,
  type ReactElement,
} from "react";
import { useRealtime, useArrivals, type Vehicle } from "./useRealtime";
import { fleetAppearance, models } from "./fleet";
import { useLocation } from "./useLocation";
import dynamic from "next/dynamic";
import {
  ChevronDown,
  ChevronUp,
  Star,
  Bookmark,
  ChevronRight,
  Navigation,
  Pin,
  PinOff,
  Search,
  X,
  Sun,
  Moon,
  BusFront,
  Footprints,
  ArrowUpRight,
  Check,
} from "lucide-react";
import {
  synthetic,
  arrivals,
  campuses,
  stops,
  localRoutes,
  serviceRoutes,
  sourceDate,
  stopArea,
  nearest,
  boardingStop,
  locateStop,
  nearbyStops,
  nearbyLimit,
  distanceLabel,
  routes,
  type Prediction,
  type Route,
} from "./network";
import {
  places,
  searchPlaces,
  useWalking,
  type Preview,
  type Request as Directions,
} from "./places";
import { useSaved } from "./useSaved";
const Saved = dynamic(() => import("./Saved"), {
  ssr: false,
  loading: () => <p role="status">Opening saved places…</p>,
});
const Alerts = dynamic(() => import("./Alerts"), { ssr: false });
const Journey = dynamic(() => import("./Journey"), {
  ssr: false,
  loading: () => <p role="status">Loading directions…</p>,
});
const MapView = dynamic(() => import("./MapView"), { ssr: false });
type Panel =
  | "saved"
  | "journey"
  | "preview"
  | "compact"
  | "board"
  | "more"
  | "campus"
  | "search"
  | "watch"
  | "watchDetails"
  | "bus"
  | "appearance";
type Theme = "System" | "Light" | "Dark";
const tint = (r: Route) => ({ "--route": r.color }) as CSSProperties;
function Badge({ route }: { route: Route }) {
  return (
    <b className="badge" style={tint(route)}>
      {route.id}
    </b>
  );
}
export default function Home() {
  const [panel, setPanel] = useState<Panel>("compact");
  const [theme, setTheme] = useState<Theme>("System");
  const [night, setNight] = useState(false);
  const [campus, setCampus] = useState(0);
  const [homeStop, setStop] = useState(0);
  const [pin, setPin] = useState(false);
  const [selectedRoute, setRoute] = useState<Route>();
  // Viewing a vehicle temporarily isolates its route without changing the
  // rider's stop, saved selection, or location preference on the map.
  const [view, setView] = useState<{
    route: Route;
    stop: number;
    back: "compact" | "board";
  }>();
  const watching = (panel === "watch" || panel === "watchDetails") && view;
  const stop = watching ? watching.stop : homeStop;
  const route = watching ? watching.route : selectedRoute;
  const [vehicle, setVehicle] = useState<Vehicle | Prediction>();
  const saved = useSaved();
  const [draft, setDraft] = useState<Directions>();
  const [savedTab, setSavedTab] = useState<"Favorites" | "Classes" | "Alerts">(
    "Favorites",
  );
  const [request, setRequest] = useState<Directions>({ from: "", to: "" });
  const [preview, setPreview] = useState<Preview>();
  const walking = useWalking(
    !synthetic &&
      (panel === "journey" || panel === "search" || panel === "saved"),
  );
  const items = useMemo(() => places(walking.router), [walking.router]);
  const showTimes =
    panel === "board" ||
    panel === "bus" ||
    panel === "watchDetails" ||
    (panel === "compact" && !!route);
  const { feed, arrivals: arrivalFeed } = useRealtime(stops[stop].id);
  const predictions = useArrivals(
    arrivalFeed,
    showTimes ? stops[stop].id : null,
    route?.id,
  );
  const tracked = !vehicle
    ? undefined
    : feed.buses.find((b) => b.id === vehicle.id && b.route === route?.id);
  const inspected = watching || panel === "bus" ? vehicle : undefined;
  const appearances = useMemo(
    () => fleetAppearance(feed.buses, arrivalFeed.rows, inspected),
    [feed.buses, arrivalFeed.rows, inspected],
  );
  const appearance = tracked && appearances.get(tracked.id);
  const [query, setQuery] = useState("");
  const { fix, following, message, stopTracking, toggleLocation } =
    useLocation();
  const user = fix?.point ?? null;
  const lastNearby = useRef<number | undefined>(undefined);
  const [near, setNear] = useState<number>();
  const [focus, setFocus] = useState(0);
  const swiped = useRef(false);
  const drag = useRef<number | null>(null);
  const sheet = useRef<HTMLElement>(null);
  const [offset, setOffset] = useState(0);
  const dark = theme === "Dark" || (theme === "System" && night);
  const [network, setNetwork] = useState<Route[]>([]);
  useEffect(() => {
    const refresh = () =>
      setNetwork((previous) => {
        const next = serviceRoutes(new Date(), true);
        return next.length === previous.length &&
          next.every((r, i) => previous[i] === r)
          ? previous
          : next;
      });
    refresh();
    const timer = setInterval(refresh, 60000);
    return () => clearInterval(timer);
  }, []);
  const local = useMemo(() => {
    const local = localRoutes(campus, network).filter((r) => !r.shuttle);
    if (near !== undefined && !pin)
      local.sort(
        (a, b) => Number(b.ids.includes(near)) - Number(a.ids.includes(near)),
      );
    if (
      stops[stop].campus !== campus ||
      local.some((r) => r.ids.includes(stop))
    )
      return local;
    // Surface a dedicated shuttle at its own stops even when omitted from campus shortcuts.
    const serving = routes.filter((r) => r.ids.includes(stop));
    return serving.length === 1 &&
      serving[0].shuttle &&
      (near === undefined || network.includes(serving[0]))
      ? serving
      : local;
  }, [campus, network, stop, near, pin]);
  const visible = useMemo(() => (route ? [route] : local), [route, local]);
  const board = showTimes
    ? arrivals(visible, stop, predictions.rows, predictions.now)
    : [];
  const next = board[0];
  const etaMessage =
    predictions.status === "loading"
      ? "Checking arrivals…"
      : predictions.status === "offline"
        ? "Arrivals unavailable"
        : "No upcoming predictions";
  const selectedArrival =
    vehicle && "trip" in vehicle
      ? board.find(
          (a) =>
            a.prediction.trip === vehicle.trip &&
            a.prediction.stop === vehicle.stop &&
            a.prediction.id === vehicle.id,
        )
      : vehicle && board.find((a) => a.prediction.id === vehicle.id);
  const other = route && !local.includes(route);
  const campusName = campuses[campus] ?? "Piscataway";
  const closest = route
    ? boardingStop(user || stops[stop].point, campus, route)
    : stop;
  function open(next: Panel) {
    setPanel(next);
    setQuery("");
    sheet.current?.scrollTo(0, 0);
  }
  useEffect(() => {
    const mode = matchMedia("(prefers-color-scheme: dark)");
    const sync = () => setNight(mode.matches);
    sync();
    mode.addEventListener("change", sync);
    try {
      const saved = localStorage.getItem("theme");
      if (saved === "Dark" || saved === "Light") setTheme(saved);
      const savedPin = localStorage.getItem("pin");
      const legacy = [
        "10071",
        "10029",
        "10065",
        "10052",
        "10039",
        "10035",
        "27767",
        "10036",
        "10059",
        null,
        "10060",
      ];
      const fixed = stops.findIndex(
        (s) =>
          s.id ===
          (localStorage.getItem("gtfs-pin") ??
            (savedPin === null ? null : legacy[+savedPin])),
      );
      if (savedPin !== null) {
        localStorage.removeItem("pin");
        if (fixed >= 0) localStorage.setItem("gtfs-pin", stops[fixed].id);
      }
      if (fixed >= 0) {
        setPin(true);
        setStop(fixed);
        setCampus(stops[fixed].campus);
      }
    } catch {}
    return () => {
      mode.removeEventListener("change", sync);
    };
  }, []);
  function exitView() {
    open(watching ? watching.back : "compact");
  }
  useEffect(() => {
    const esc = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        if (panel === "watchDetails") open("watch");
        else exitView();
      }
    };
    window.addEventListener("keydown", esc);
    return () => window.removeEventListener("keydown", esc);
  }, [panel, watching]);
  function directions(to = "", from = user ? "here" : "s:" + stops[stop].id) {
    setRequest({ from, to });
    open("journey");
  }
  function showSaved(tab: typeof savedTab = "Favorites", pair?: Directions) {
    setDraft(pair);
    setSavedTab(tab);
    open("saved");
  }
  function compareDepartures() {
    setRequest({
      from: user ? "here" : "s:" + stops[stop].id,
      to: "",
      catchAt: { stop, route: route?.id },
    });
    open("journey");
  }
  function lock(value: boolean, id = stop) {
    setPin(value);
    try {
      if (value) localStorage.setItem("gtfs-pin", stops[id].id);
      else localStorage.removeItem("gtfs-pin");
    } catch {}
  }
  function chooseStop(id: number) {
    setStop(id);
    setCampus(stops[id].campus);
    stopTracking();
    if (pin) lock(true, id);
    setRoute(route?.ids.includes(id) ? route : undefined);
    open("compact");
    setFocus((f) => f + 1);
  }
  function select(r?: Route) {
    if (r && !local.includes(r)) stopTracking();
    setRoute(r);
    if (!pin) {
      const point = user ?? stops[stop].point;
      setStop(
        r
          ? boardingStop(point, campus, r)
          : (near ??
              nearest(
                point,
                stops.flatMap((s, i) => (s.campus === campus ? [i] : [])),
              )),
      );
    }
    open(panel === "board" ? "board" : "compact");
    setFocus((f) => f + 1);
  }
  function inspect(r: Route, selected: Vehicle) {
    setView({
      route: r,
      stop:
        pin || r.ids.includes(stop)
          ? stop
          : boardingStop(user ?? stops[stop].point, campus, r),
      back: panel === "board" ? "board" : "compact",
    });
    setVehicle(selected);
    open("watch");
  }
  function bus(r: Route, selected: Prediction) {
    select(r);
    setVehicle(selected);
    open("bus");
  }
  useEffect(() => {
    if (watching) return;
    if (!fix || pin) {
      lastNearby.current = undefined;
      setNear(undefined);
      return;
    }
    const nearby = locateStop(
      fix.point,
      fix.accuracy,
      network,
      lastNearby.current,
    );
    if (nearby === null) return;
    if (lastNearby.current === undefined) setFocus((f) => f + 1);
    lastNearby.current = nearby;
    setNear(nearby);
    const area = stops[nearby].campus;
    setCampus(area);
    if (route && !route.ids.some((i) => stops[i].campus === area)) {
      setRoute(undefined);
      setStop(nearby);
    } else
      setStop((current) =>
        route
          ? boardingStop(fix.point, area, route, current, fix.accuracy)
          : nearby,
      );
  }, [fix, pin, network, route, watching]);
  const trayTouch = useRef<number | null>(null);
  const chips = (
    <div
      className="chips"
      onTouchStart={(e) => {
        trayTouch.current = e.touches[0].clientY;
      }}
      onTouchEnd={(e) => {
        if (
          panel === "compact" &&
          trayTouch.current !== null &&
          trayTouch.current - e.changedTouches[0].clientY > 32
        )
          open("board");
        trayTouch.current = null;
      }}
    >
      {(other ? [route] : local).map((r) => (
        <button
          key={r.id}
          style={tint(r)}
          aria-pressed={route === r}
          className={route ? "filtering" : ""}
          onClick={() => select(route === r ? undefined : r)}
        >
          {r.id}
        </button>
      ))}
      {other && (
        <button onClick={() => select()}>
          {route.id.length > 6 ? "Back" : "Back to " + campusName}
        </button>
      )}
      <button onClick={() => open("more")}>
        More <span>•••</span>
      </button>
    </div>
  );
  const stopRow = (
    <div className="stop flex items-center justify-between gap-2">
      <button
        className="flex min-w-0 items-center gap-1.5"
        onClick={() => open("search")}
      >
        <Navigation size={16} fill="currentColor" />
        <strong className="truncate">{stops[stop].name}</strong>
        <ChevronDown size={17} />
      </button>
      <button
        className={"pin " + (pin ? "fixedStop" : "")}
        aria-pressed={pin}
        onClick={() => {
          lock(!pin);
          if (pin && route && !route.ids.includes(stop)) setStop(closest);
        }}
      >
        {pin ? <PinOff /> : <Pin />}
        {pin ? "Pinned" : "Pin stop"}
      </button>
    </div>
  );
  const term = query.trim().toLowerCase();
  const matches = (text: string) => text.toLowerCase().includes(term);
  function savable(id: string, label: string, content: ReactElement) {
    if (synthetic || !(panel === "search" || panel === "more")) return content;
    const marked = saved.value.stars.includes(id);
    return (
      <div key={id} className="savable">
        {content}
        <button
          className="icon-action"
          aria-label={(marked ? "Unsave " : "Save ") + label}
          aria-pressed={marked}
          onClick={() => saved.toggle(id)}
        >
          <Star fill={marked ? "currentColor" : "none"} size={19} />
        </button>
      </div>
    );
  }
  const row = (r: Route) =>
    savable(
      "r:" + r.id,
      r.id + " route",
      <button className="row" key={r.id} onClick={() => select(r)}>
        <Badge route={r} />
        <span>{r.title}</span>
        <ChevronRight />
      </button>,
    );
  const nearby = useMemo(
    () => (user ? nearbyStops(user, network) : []),
    [user, network],
  );
  const alternatives = nearby
    .filter(
      (s) =>
        s.i !== stop &&
        s.meters <= nearbyLimit &&
        s.lines.length &&
        (!route || route.ids.includes(s.i)),
    )
    .slice(0, 3);
  const results = (
    user ? nearby.map((s) => s.i) : stops.map((_, i) => i)
  ).filter((i) => matches(stops[i].name + " " + stopArea(i)));
  function stopOption(i: number) {
    const info = nearby.find((s) => s.i === i);
    return savable(
      "s:" + stops[i].id,
      stops[i].name + " stop",
      <button className="row" key={i} onClick={() => chooseStop(i)}>
        <span>
          {stops[i].name}
          {info && (
            <small className="block">
              {stopArea(i)} ·{" "}
              {info.lines.map((r) => r.id).join(" · ") || "No scheduled routes"}
            </small>
          )}
        </span>
        <small className="whitespace-nowrap">
          {info ? distanceLabel(info.meters) : stopArea(i)}
        </small>
        {stop === i && <Check />}
      </button>,
    );
  }
  const found = routes.filter((r) => matches(r.id + " " + r.title));
  const buildings = useMemo(
    () =>
      panel === "search" && term
        ? searchPlaces(
            items.filter((p) => p.building),
            term,
          ).slice(0, 12)
        : [],
    [items, panel, term],
  );
  const compact = panel === "compact" || panel === "preview";
  const strip = panel === "watch";
  const canExpand = compact || strip;
  const collapse = panel === "watchDetails" ? "watch" : "compact";
  const expand = strip
    ? "watchDetails"
    : panel === "preview"
      ? "journey"
      : "board";
  const shownLabel = tracked ? tracked.label : vehicle?.label;
  const icons = { Light: Sun, Dark: Moon, System: dark ? Moon : Sun };
  const ThemeIcon = dark ? Moon : Sun;
  return (
    <main
      data-dark={dark}
      className={
        watching ? "bus-view" : panel === "preview" ? "trip-map" : undefined
      }
    >
      <MapView
        inspectBus={watching ? vehicle?.id : null}
        onExitBus={watching ? exitView : undefined}
        preview={panel === "preview" ? preview : undefined}
        dark={dark}
        visible={visible}
        stop={stop}
        focus={focus}
        user={user}
        onStop={chooseStop}
        buses={feed.buses}
        appearances={appearances}
        clockOffset={feed.clockOffset}
        onBus={inspect}
      />
      <header className="flex items-center justify-between">
        <div className="context flex items-center gap-2">
          <button className="area" onClick={() => open("campus")}>
            <Navigation size={15} fill="currentColor" />
            {campusName}
            <ChevronDown size={16} />
          </button>
          <button className="feed-status" onClick={() => open("appearance")}>
            {synthetic
              ? "DEMO"
              : feed.status === "loading"
                ? "…"
                : feed.status === "offline"
                  ? "OFF"
                  : feed.buses.some((b) =>
                        visible.some((r) => r.id === b.route),
                      )
                    ? "LIVE"
                    : "NO GPS"}
          </button>
        </div>
        <div className="tools flex gap-2">
          <button
            aria-label="Search stops and routes"
            onClick={() => open("search")}
          >
            <Search />
          </button>
          <button
            aria-label="Find my location"
            aria-pressed={following}
            onClick={toggleLocation}
          >
            <Navigation />
          </button>
          <button aria-label="Appearance" onClick={() => open("appearance")}>
            <ThemeIcon />
          </button>
        </div>
      </header>
      {!synthetic &&
        (saved.value.changes || saved.value.classes.some((c) => c.remind)) && (
          <Alerts
            value={saved.value}
            fix={fix}
            blocked={!!message || !compact}
            onOpen={(tab) => showSaved(tab)}
          />
        )}
      {!watching && message && (
        <div className="notice" role="status">
          {message}
        </div>
      )}
      <section
        aria-label="Transit"
        className={
          "sheet " + (strip ? "bus-strip" : compact ? "compact" : "expanded")
        }
        style={{
          transform: offset ? "translateY(" + offset + "px)" : undefined,
        }}
        ref={sheet}
      >
        <button
          aria-description={
            strip && route
              ? [
                  route.id,
                  shownLabel,
                  !tracked
                    ? "GPS unavailable"
                    : synthetic
                      ? "Simulation"
                      : "Estimated movement",
                ]
                  .filter(Boolean)
                  .join(" · ")
              : undefined
          }
          aria-label={
            strip
              ? "Show bus details"
              : panel === "preview"
                ? "Trip details"
                : compact
                  ? "Expand arrivals"
                  : "Collapse panel"
          }
          onClick={(e) => {
            if (!swiped.current || e.detail === 0)
              open(canExpand ? expand : collapse);
          }}
          className="handle"
          onPointerDown={(e) => {
            swiped.current = false;
            drag.current = e.clientY;
            e.currentTarget.setPointerCapture(e.pointerId);
          }}
          onPointerMove={(e) => {
            if (drag.current !== null)
              setOffset(
                Math.max(
                  canExpand ? -260 : 0,
                  Math.min(canExpand ? 0 : 350, e.clientY - drag.current),
                ),
              );
          }}
          onPointerCancel={() => {
            drag.current = null;
            setOffset(0);
          }}
          onPointerUp={(e) => {
            if (drag.current === null) return;
            const delta = e.clientY - drag.current;
            drag.current = null;
            setOffset(0);
            if (Math.abs(delta) > 24) {
              swiped.current = true;
              if (canExpand && delta < 0) open(expand);
              if (!canExpand && delta > 0) open(collapse);
            }
          }}
        >
          {strip && route && (
            <>
              <span className="watch-line" style={tint(route)}>
                <BusFront size={17} />
                {route.id}
              </span>
              {shownLabel && <strong>#{shownLabel}</strong>}
              {synthetic && <span className="watch-status">Demo</span>}
              {!tracked && (
                <span className="watch-status" role="status">
                  GPS unavailable
                </span>
              )}
              <ChevronUp size={23} strokeWidth={2.6} />
            </>
          )}
        </button>
        {!canExpand && (
          <button
            className="close"
            aria-label="Close"
            onClick={() => open(collapse)}
          >
            <X size={20} />
          </button>
        )}
        {panel === "saved" && !synthetic && (
          <Saved
            source={{ items, fix, router: walking.router }}
            saved={saved}
            from={user ? "here" : "s:" + stops[stop].id}
            initial={savedTab}
            draft={draft}
            onRoute={select}
            onStop={chooseStop}
            onSearch={() => open("search")}
            failed={walking.failed}
            retry={walking.retry}
            onTrip={(trip) => {
              setRequest(trip);
              open("journey");
            }}
          />
        )}
        {panel === "journey" && (
          <Journey
            {...walking}
            saved={saved}
            onClass={() => showSaved("Classes", request)}
            fix={fix}
            items={items}
            request={request}
            onChange={setRequest}
            onMap={(trip) => {
              setPreview(trip);
              open("preview");
            }}
          />
        )}
        {panel === "preview" && preview && (
          <div className="summary">
            <button
              className="destination truncate"
              onClick={() => open("journey")}
            >
              <strong className="block truncate">{preview.title}</strong>
              <small>{preview.detail}</small>
            </button>
            <button
              className="pin"
              aria-label="Exit directions"
              onClick={() => open("compact")}
            >
              <X />
            </button>
          </div>
        )}
        {(panel === "compact" || panel === "board") && (
          <>
            {chips}
            {!compact && stopRow}
            {compact && !route ? null : !visible.length ? (
              <p>
                No campus routes in this service window. Browse More for the
                full network.
              </p>
            ) : !route && !visible.some((r) => r.ids.includes(stop)) ? (
              <button
                className="empty"
                onClick={() =>
                  chooseStop(stops.findIndex((s) => s.campus === campus))
                }
              >
                No matching buses · Switch to {campusName} →
              </button>
            ) : route && !route.ids.includes(stop) ? (
              <button className="empty" onClick={() => chooseStop(closest)}>
                {route.id} skips this stop · Use {stops[closest].name} →
              </button>
            ) : compact ? (
              <div className="summary">
                <button className="destination" onClick={() => open("search")}>
                  <span className="flex items-center gap-1">
                    <strong className="truncate">{stops[stop].name}</strong>
                    <ChevronDown size={17} />
                  </span>
                  <small>{next ? "Toward " + next.dest : etaMessage}</small>
                </button>
                <button
                  className="eta"
                  onClick={() => open("board")}
                  aria-label="View all arrivals"
                >
                  {next?.eta ?? "—"}
                </button>
              </div>
            ) : (
              <>
                <h2>
                  Upcoming arrivals{" "}
                  {next && (
                    <small>{synthetic ? "Simulated" : "TripShot"}</small>
                  )}
                </h2>
                {!next && <p role="status">{etaMessage}</p>}
                {board.map((a) => (
                  <button
                    className="row"
                    key={JSON.stringify([
                      a.route.id,
                      a.prediction.trip,
                      a.prediction.at,
                      a.prediction.id,
                    ])}
                    onClick={() => bus(a.route, a.prediction)}
                  >
                    <Badge route={a.route} />
                    <span>{a.dest}</span>
                    <strong>{a.eta}</strong>
                    <ChevronRight />
                  </button>
                ))}
              </>
            )}
          </>
        )}
        {panel === "board" && !synthetic && (
          <button className="trip-action" onClick={compareDepartures}>
            <BusFront /> {user ? "Can I catch it?" : "Compare departures"}{" "}
            <ChevronRight />
          </button>
        )}
        {panel === "board" && !synthetic && (
          <button
            className="trip-action"
            onClick={() => directions(user ? "s:" + stops[stop].id : "")}
          >
            <Footprints />
            {user ? "Walk to this stop" : "Directions from this stop"}
            <ChevronRight />
          </button>
        )}
        {panel === "board" && alternatives.length > 0 && (
          <>
            <h3>Nearby stops · straight line</h3>
            {alternatives.map((s) => stopOption(s.i))}
          </>
        )}
        {(panel === "more" || panel === "search") && (
          <>
            <h1>{panel === "more" ? "All routes" : "Find a stop or route"}</h1>
            <label className="search">
              <Search size={19} />
              <input
                type="search"
                autoFocus={panel === "search"}
                placeholder={
                  panel === "more"
                    ? "Search routes"
                    : "Search by name or campus"
                }
                value={query}
                onChange={(e) => setQuery(e.target.value)}
              />
            </label>
            {panel === "search" && (
              <>
                {!synthetic && !term && (
                  <button className="trip-action" onClick={() => directions()}>
                    <Footprints />
                    Plan a trip
                    <ChevronRight />
                  </button>
                )}
                {!synthetic && !term && (
                  <button className="trip-action" onClick={() => showSaved()}>
                    <Bookmark />
                    Saved trips and classes
                    <ChevronRight />
                  </button>
                )}
                {saved.temporary && (
                  <p role="status">
                    Storage unavailable · Saves last only in this tab.
                  </p>
                )}
                <h3>{user ? "Stops by distance · straight line" : "Stops"}</h3>
                {results.map(stopOption)}
                {buildings.length > 0 && (
                  <>
                    <h3>Buildings</h3>
                    {buildings.map((p) =>
                      savable(
                        p.id,
                        p.name + " building",
                        <button
                          key={p.id}
                          className="row"
                          onClick={() => directions(p.id)}
                        >
                          <span>
                            {p.name}
                            <small className="block">
                              {p.area} {p.number && "· " + p.number}
                            </small>
                          </span>
                          <ChevronRight />
                        </button>,
                      ),
                    )}
                  </>
                )}
                {term && walking.failed && (
                  <button className="trip-action" onClick={walking.retry}>
                    Building search unavailable · Retry
                  </button>
                )}
              </>
            )}
            {panel === "more" && !term ? (
              <>
                <h3>Serving {campusName}</h3>
                <div className="chips">
                  {local.map((r) => (
                    <button
                      style={tint(r)}
                      key={r.id}
                      onClick={() => select(r)}
                    >
                      {r.id}
                    </button>
                  ))}
                </div>
                <h3>Other routes</h3>
                {routes.filter((r) => !local.includes(r)).map(row)}
              </>
            ) : (
              <>
                <h3>Routes</h3>
                {found.map(row)}
                {!found.length && <p>No matching routes</p>}
              </>
            )}
          </>
        )}
        {panel === "campus" && (
          <>
            <h1>Choose campus</h1>
            {pin && <p>Your pinned stop stays selected until you change it.</p>}
            {campuses.map((c, i) => (
              <button
                key={c}
                className="row"
                onClick={() => {
                  stopTracking();
                  setCampus(i);
                  setRoute(undefined);
                  if (!pin) setStop(stops.findIndex((s) => s.campus === i));
                  open("compact");
                }}
              >
                <span>{c}</span>
                {i === campus && <Check />}
              </button>
            ))}
          </>
        )}
        {panel === "appearance" && (
          <>
            <h1>Appearance</h1>
            {(["System", "Light", "Dark"] as const).map((t) => {
              const Icon = icons[t];
              return (
                <button
                  className="row"
                  key={t}
                  onClick={() => {
                    setTheme(t);
                    try {
                      localStorage.setItem("theme", t);
                    } catch {}
                    open("compact");
                  }}
                >
                  <Icon />
                  <span>{t}</span>
                  {t === theme && <Check />}
                </button>
              );
            })}
            <h2>About this map</h2>
            {synthetic ? (
              <p>
                Synthetic test data. All routes, stops, positions and times are
                simulated. Do not use for travel.
              </p>
            ) : (
              <p>
                Independent Rutgers transit prototype. Routes and stops from
                Rutgers TripShot GTFS ({sourceDate} UTC). Lines show the most
                common scheduled pattern. TripShot vehicle positions refresh
                about every 15 seconds. Map movement is estimated and may extend
                up to 45 metres past the latest report. OFF means the feed is
                unavailable. NO GPS means no fresh positions match the displayed
                routes. Arrival predictions come from TripShot trip updates and
                can change. Due means under a minute. Use TripShot for travel.
                Location stays on this device. Campus is estimated from nearby
                stops. Nearby stops use straight-line estimates. Directions use
                mapped paths to approximate approaches. Entrances and curbs are
                unverified. Use the location arrow to turn automatic detection
                on or off.
              </p>
            )}
            <a
              className="row"
              href="https://rutgers.tripshot.com/"
              target="_blank"
              rel="noreferrer"
            >
              Official tracker <ArrowUpRight />
            </a>
          </>
        )}
        {(panel === "bus" || panel === "watchDetails") && route && (
          <>
            <h1 className="flex items-center gap-3">
              <BusFront />
              {route.id} · {shownLabel ? "Bus " + shownLabel : "Arrival"}
            </h1>
            <p>{route.title}</p>
            {vehicle && ("trip" in vehicle || selectedArrival) && (
              <p>
                {selectedArrival
                  ? stops[stop].name + " · " + selectedArrival.eta
                  : "Prediction no longer available"}
              </p>
            )}
            {vehicle?.id && (
              <p>
                {tracked
                  ? (synthetic
                      ? "Simulated position · "
                      : "TripShot position · ") +
                    new Date(tracked.time * 1000).toLocaleTimeString() +
                    " · Map movement estimated"
                  : "Position no longer available on this route"}
              </p>
            )}
            {appearance && (
              <p className="bus-type">
                {appearance.evidence === "conflict"
                  ? "Fleet identity uncertain · Generic model"
                  : appearance.variant === "generic"
                    ? "Bus type unknown · Generic model"
                    : "Likely " +
                      models[appearance.variant] +
                      " · Illustrative exterior"}
              </p>
            )}
            {!synthetic && (
              <button className="trip-action" onClick={compareDepartures}>
                <BusFront /> {user ? "Can I catch it?" : "Compare departures"}{" "}
                <ChevronRight />
              </button>
            )}
            {panel === "bus" && tracked && (
              <button
                className="trip-action"
                onClick={() => inspect(route, tracked)}
              >
                <Navigation />
                View bus on map
                <ChevronRight />
              </button>
            )}
            <h3>Route stops</h3>
            {(
              route.patterns[tracked?.pattern ?? vehicle?.pattern ?? 0] ??
              route.patterns[0]
            ).ids.map((id, seq) => (
              <button key={seq} className="row" onClick={() => chooseStop(id)}>
                <Badge route={route} />
                <span>{stops[id].name}</span>
                <ChevronRight />
              </button>
            ))}
          </>
        )}
      </section>
    </main>
  );
}
