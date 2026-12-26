"use client";
import { LocateFixed, X } from "lucide-react";
import { useBusCamera } from "./useBusCamera";
import type { Preview } from "./places";
import { pathFor } from "./geometry";
import { useEffect, useRef, useState } from "react";
import { Map as GLMap, Marker, LngLatBounds } from "maplibre-gl";
import { campusStyle } from "./mapStyle";
import { distance } from "./network";
import { endTime, updateMotion, position } from "./motion";
import type { Appearance } from "./fleet";
import type { FleetPin } from "./busLayer";
import { cameraResolution, entryZoom, nearLivingston } from "./landmarks";
import { stops, type Route, type Point } from "./network";
import type { Vehicle } from "./useRealtime";
const boundsCache = new Map<number, LngLatBounds>();
function routeBounds(index: number) {
  let bounds = boundsCache.get(index);
  if (!bounds) {
    bounds = new LngLatBounds();
    for (const point of pathFor(index)) bounds.extend(point);
    boundsCache.set(index, bounds);
  }
  return bounds;
}
type Props = {
  inspectBus?: string | null;
  onExitBus?: () => void;
  preview?: Preview;
  buses: Vehicle[];
  appearances?: ReadonlyMap<string, Appearance>;
  clockOffset: number;
  dark: boolean;
  visible: Route[];
  stop: number;
  user: Point | null;
  focus: number;
  onStop: (id: number) => void;
  onBus: (r: Route, i: Vehicle) => void;
};
export default function MapView(props: Props) {
  const host = useRef<HTMLDivElement>(null);
  const [map, setMap] = useState<GLMap>();
  const [error, setError] = useState(false);
  const { dark, visible, stop, user, focus, preview, inspectBus, onExitBus } =
    props;
  const immersive = !!inspectBus && !!onExitBus;
  const selectedPattern = inspectBus
    ? props.buses.find((b) => b.id === inspectBus)?.pattern
    : undefined;
  const firstPositions = useRef<(() => void) | null>(null);
  const latest = useRef(props);
  latest.current = props;
  useEffect(() => {
    let m: GLMap;
    try {
      m = new GLMap({
        container: host.current!,
        style: campusStyle(dark),
        center: stops[stop].point,
        zoom: 14,
        attributionControl: false,
        dragRotate: false,
        pitchWithRotate: true,
        minZoom: 9,
        maxZoom: 20,
      });
    } catch {
      setError(true);
      return;
    }
    m.on("error", () => setError(true));
    m.on("idle", () => {
      if (m.isStyleLoaded()) setError(false);
    });
    setMap(m);
    return () => {
      m.remove();
    };
  }, []);
  const previousTheme = useRef(dark);
  useEffect(() => {
    if (!map || dark === previousTheme.current) return;
    previousTheme.current = dark;
    setError(false);
    map.setStyle(campusStyle(dark), { diff: false });
  }, [map, dark]);
  useEffect(() => {
    if (!map || immersive) return;
    const labels: Marker[] = [];
    for (const [name, x, y] of [
      ["Busch", -74.459, 40.528],
      ["Livingston", -74.441, 40.529],
      ["College Ave", -74.456, 40.4975],
      ["Douglass", -74.444, 40.484],
      ["Cook", -74.433, 40.48],
    ] as const) {
      const label = document.createElement("div");
      label.className = "campusLabel";
      label.innerText = name;
      labels.push(new Marker({ element: label }).setLngLat([x, y]).addTo(map));
    }
    return () => labels.forEach((label) => label.remove());
  }, [map, immersive]);

  // Preserve shared stops (including the selected label) across route changes.
  const keyboardBus = useRef<string | null>(null);
  const stations = useRef(new Map<number, Marker>());
  useEffect(() => {
    const markers = stations.current;
    return () => {
      markers.forEach((marker) => marker.remove());
      markers.clear();
    };
  }, [map]);
  useEffect(() => {
    if (!map) return;
    // Hidden MapLibre markers still reproject on every camera frame.
    const ids = new Set(immersive ? [] : visible.flatMap((r) => r.ids));
    if (!immersive) ids.add(stop);
    for (const [i, marker] of stations.current) {
      if (!ids.has(i)) {
        marker.remove();
        stations.current.delete(i);
      }
    }
    for (const i of ids) {
      let marker = stations.current.get(i);
      if (!marker) {
        const el = document.createElement("button");
        el.className = "station";
        el.title = stops[i].name;
        el.setAttribute("aria-label", el.title);
        el.onclick = () => latest.current.onStop(i);
        marker = new Marker({ element: el })
          .setLngLat(stops[i].point)
          .addTo(map);
        stations.current.set(i, marker);
      }
      const el = marker.getElement();
      el.style.setProperty(
        "--ink",
        visible.length === 1 ? visible[0].color : "#283549",
      );
      el.classList.toggle("chosen", i === stop);
      if (i === stop && !el.firstChild) {
        const tag = document.createElement("span");
        tag.textContent = stops[i].name;
        el.append(tag);
      } else if (i !== stop && el.firstChild) el.replaceChildren();
    }
  }, [map, visible, stop, immersive]);
  useEffect(() => {
    if (!map || preview) return;
    function paint() {
      if (!map || map.getSource("routes")) return;
      map.addSource("routes", {
        type: "geojson",
        data: {
          type: "FeatureCollection",
          features: visible.map((r, j) => ({
            type: "Feature",
            properties: {
              color: r.id === "LX" ? "#ed1028" : r.color,
              offset: visible.length === 1 ? 0 : ((j % 3) - 1) * 3,
            },
            geometry: {
              type: "LineString",
              coordinates: pathFor(
                (r.patterns[selectedPattern ?? 0] ?? r.patterns[0]).path,
              ),
            },
          })),
        },
      });
      for (const border of [true, false])
        map.addLayer({
          id: border ? "edge" : "path",
          type: "line",
          source: "routes",
          layout: { "line-cap": "round", "line-join": "round" },
          paint: {
            "line-color": border ? "#fff" : ["get", "color"],
            "line-offset": ["get", "offset"],
            "line-width": (visible.length === 1 ? 5 : 3.5) + (border ? 3 : 0),
          },
        });
    }
    map.on("style.load", paint);
    if (map.getStyle()?.layers) paint();
    return () => {
      map.off("style.load", paint);
      if (map.getLayer("path")) {
        map.removeLayer("path");
        map.removeLayer("edge");
        map.removeSource("routes");
      }
    };
  }, [map, visible, dark, preview, selectedPattern]);
  useEffect(() => {
    if (!map || !preview) return;
    const m = map;
    const legs = preview.legs.filter((leg) => leg.path.length > 1);
    if (!legs.length) return;
    const bounds = new LngLatBounds();
    for (const leg of legs) for (const point of leg.path) bounds.extend(point);
    function paintTrip() {
      if (m.getSource("trip")) return;
      m.addSource("trip", {
        type: "geojson",
        data: {
          type: "FeatureCollection",
          features: legs.map((leg) => ({
            type: "Feature",
            geometry: { type: "LineString", coordinates: leg.path },
            properties: {
              bus: !!leg.color,
              color: leg.color ?? (dark ? "#82c8ff" : "#1553aa"),
            },
          })),
        },
      });
      for (const bus of [true, false])
        for (const edge of [true, false]) {
          m.addLayer({
            id: "trip-" + bus + "-" + edge,
            source: "trip",
            type: "line",
            filter: ["==", ["get", "bus"], bus],
            layout: { "line-cap": "round", "line-join": "round" },
            paint: {
              "line-color": edge
                ? dark
                  ? "#142433"
                  : "white"
                : ["get", "color"],
              "line-width": edge ? 8 : 5,
              ...(!bus && !edge ? { "line-dasharray": [0.2, 1.65] } : {}),
            },
          });
        }
    }
    m.on("style.load", paintTrip);
    if (m.getStyle()?.layers) paintTrip();
    const endpoints = [legs[0].path[0], legs.at(-1)!.path.at(-1)!];
    const pins = endpoints.map((p, i) => {
      const el = document.createElement("div");
      el.className = "trip-marker";
      el.textContent = i ? "B" : "A";
      return new Marker({ element: el }).setLngLat(p).addTo(m);
    });
    const change = preview.change;
    let placeLabel: (() => void) | undefined;
    if (change) {
      bounds.extend(change.point);
      const el = document.createElement("div");
      el.className = "trip-change";
      const label = document.createElement("span");
      label.textContent = "⇄ " + change.route;
      el.append(label);
      el.style.background = change.color;
      el.setAttribute("role", "img");
      el.setAttribute(
        "aria-label",
        "Change to " + change.route + " at " + change.name,
      );
      pins.push(new Marker({ element: el }).setLngLat(change.point).addTo(m));
      // A short second ride may put the transfer next to B at phone zoom.
      // Keep the dot fixed and fit its label on the less crowded side.
      placeLabel = () => {
        const width = m.getContainer().clientWidth;
        const p = m.project(change.point);
        let left = p.x - (width >= 800 ? 395 : 0);
        let right = width - p.x;
        for (const end of endpoints) {
          const q = m.project(end);
          if (Math.abs(q.y - p.y) >= 30) continue;
          if (q.x < p.x) left = Math.min(left, p.x - q.x - 14);
          else right = Math.min(right, q.x - p.x - 14);
        }
        el.classList.toggle("label-left", left > right);
      };
      m.on("moveend", placeLabel);
    }
    function fit() {
      const width = m.getContainer().clientWidth,
        height = m.getContainer().clientHeight;
      m.fitBounds(bounds, {
        padding: {
          left: width >= 800 ? 435 : 40,
          right: 40,
          top: Math.min(114, height * 0.29),
          bottom: Math.min(width >= 800 ? 60 : 150, height * 0.35),
        },
        duration: 0,
        maxZoom: 17,
      });
    }
    fit();
    placeLabel?.();
    m.on("resize", fit);
    return () => {
      m.off("resize", fit);
      if (placeLabel) m.off("moveend", placeLabel);
      m.off("style.load", paintTrip);
      for (const pin of pins) pin.remove();
      for (const bus of [true, false])
        for (const edge of [true, false]) {
          const id = "trip-" + bus + "-" + edge;
          if (m.getLayer(id)) m.removeLayer(id);
        }
      if (m.getSource("trip")) m.removeSource("trip");
    };
  }, [map, preview, dark]);

  // Spend the smaller raster budget only on the orbiting camera. The
  // route overview and every HTML control retain their native resolution.
  const inspecting = !!inspectBus;
  useEffect(() => {
    if (!map) return;
    const { clientWidth, clientHeight } = map.getContainer();
    const short = Math.min(clientWidth, clientHeight);
    const native = window.devicePixelRatio || 1;
    const budget = cameraResolution(short, native);
    const ratio = inspecting ? budget.initial : native;
    if (ratio !== map.getPixelRatio()) map.setPixelRatio(ratio);
    if (!inspecting || ratio <= 1.5 || short > 500) return;
    let pending = 0;
    const observe = () => {
      if (
        pending ||
        document.hidden ||
        map.isMoving() ||
        !map.getLayer("bus-vehicles")
      )
        return;
      const next = budget.sample(performance.now());
      if (next >= ratio) return;
      pending = requestAnimationFrame(() => {
        pending = 0;
        if (map.isMoving() || document.hidden) return;
        map.off("render", observe);
        map.setPixelRatio(next);
      });
    };
    map.on("render", observe);
    return () => {
      cancelAnimationFrame(pending);
      map.off("render", observe);
    };
  }, [map, inspecting]);

  const fleet = useRef(new Map<string, FleetPin>());
  const { previous, follow, north, compass, detached, recenter } = useBusCamera(
    map,
    fleet,
    inspectBus,
    focus,
  );
  useEffect(() => {
    if (!map || preview || inspectBus) return;
    const original = previous.current;
    previous.current = null;
    function fit() {
      if (!map) return;
      const desktop = innerWidth >= 800;
      const bounds = new LngLatBounds();
      for (const r of visible) bounds.extend(routeBounds(r.patterns[0].path));
      for (const bus of latest.current.buses) {
        if (visible.some((r) => r.id === bus.route)) bounds.extend(bus.point);
      }
      if (!visible.length) bounds.extend(stops[stop].point);
      if (
        latest.current.user &&
        distance(latest.current.user, stops[stop].point) < 1200
      )
        bounds.extend(latest.current.user);
      const left = desktop ? 432 : 44;
      const height = map.getContainer().clientHeight;
      const safeTop =
        parseFloat(
          getComputedStyle(
            map.getContainer().parentElement!.querySelector("header")!,
          ).top,
        ) || 14;
      map.fitBounds(bounds, {
        pitch: 0,
        padding: {
          top: Math.min(112 + safeTop, height * 0.3),
          bottom: desktop
            ? 48
            : Math.min(visible.length === 1 ? 195 : 125, height * 0.34),
          left,
          right: 44,
        },
        duration: 0,
        maxZoom: 15,
      });
    }
    if (original && original.focus === focus) {
      const { center, zoom, bearing, pitch } = original;
      map.easeTo({
        center,
        zoom,
        bearing,
        pitch,
        duration: matchMedia("(prefers-reduced-motion: reduce)").matches
          ? 0
          : 420,
      });
    } else fit();
    const cancelFit = () => {
      firstPositions.current = null;
    };
    if (!original && !latest.current.buses.length) firstPositions.current = fit;
    map.on("movestart", cancelFit);
    map.on("resize", fit);
    return () => {
      cancelFit();
      map.off("movestart", cancelFit);
      map.off("resize", fit);
    };
  }, [map, visible, stop, focus, preview, inspectBus, previous]);
  useEffect(() => {
    const markers = fleet.current;
    return () => {
      markers.forEach(({ marker }) => marker.remove());
      markers.clear();
    };
  }, [map]);
  useEffect(() => {
    if (!map || preview) return;
    if (props.buses.length && firstPositions.current) {
      firstPositions.current();
      firstPositions.current = null;
    }
    const active = new Set<string>();
    const now = performance.now();
    const reduced = matchMedia("(prefers-reduced-motion: reduce)");
    const expiries: number[] = [];
    const moving = new Set<FleetPin>();
    for (const bus of props.buses) {
      if (inspectBus && inspectBus !== bus.id) continue;
      const route = visible.find((r) => r.id === bus.route);
      if (!route) continue;
      active.add(bus.id);
      const previous = fleet.current.get(bus.id);
      const shape = route.patterns[bus.pattern] ?? route.patterns[0];
      const motion = updateMotion(
        previous?.motion,
        bus,
        pathFor(shape.path),
        now,
        reduced.matches || !route.patterns[bus.pattern]
          ? undefined
          : {
              age: props.clockOffset + now / 1000 - bus.time,
              stops: shape.ids.map((i) => stops[i].point),
            },
      );
      let marker = previous?.marker;
      if (!marker) {
        const el = document.createElement("button");
        el.className = "bus";
        el.innerHTML =
          '<svg width="14" height="16" viewBox="0 0 16 18" fill="none" stroke="currentColor" stroke-width="1.7"><rect x="2" y="2" width="12" height="13" rx="3"/><path d="M2 10h12M5 12.5h1m4 0h1M5 15v2m6-2v2"/></svg>';

        el.append(document.createTextNode(route.id));
        marker = new Marker({
          element: el,
          anchor: "bottom",
          subpixelPositioning: true,
        })
          .setLngLat(position(motion, now))
          .addTo(map);
      }
      const { variant, number } = props.appearances?.get(bus.id) ?? {
        variant: "generic",
        number: "",
      };
      const selected = inspectBus === bus.id;
      const entry = {
        variant,
        number,
        selected,
        paintKey: [variant, number, selected, bus.route].join("/"),
        marker,
        motion,
        frameTime: now,
        modelEligible: !!route.patterns[bus.pattern],
      };
      fleet.current.set(bus.id, entry);
      moving.add(entry);
      if (motion.prediction && motion.prediction.expires > now) {
        // Wake once if no replacement arrives. Never run frames while idle.
        const pin = marker;
        expiries.push(
          window.setTimeout(
            () => {
              pin.setLngLat(position(motion, Infinity));
              entry.frameTime = Infinity;
              follow.current?.();
              map.triggerRepaint();
            },
            Math.ceil(motion.prediction.expires - now),
          ),
        );
      }
      const el = marker.getElement();
      el.tabIndex = immersive ? -1 : 0;
      el.lastChild!.textContent = route.id;
      el.title = route.id + " bus " + (bus.label ?? "");
      el.setAttribute("aria-label", el.title);
      el.style.background = route.id === "LX" ? "#e40d27" : route.color;
      el.onclick = (event) => {
        keyboardBus.current = event.detail === 0 ? bus.id : null;
        latest.current.onBus(route, bus);
      };
    }
    for (const [id, { marker }] of fleet.current) {
      if (!active.has(id)) {
        marker.remove();
        fleet.current.delete(id);
      }
    }
    // The pins, models and optional camera share a single animation clock.
    let frame = 0;
    function draw(time: number) {
      for (const entry of moving) {
        const { marker, motion } = entry;
        const done = reduced.matches || time >= endTime(motion);
        entry.frameTime = reduced.matches ? Infinity : time;
        marker.setLngLat(position(motion, entry.frameTime));
        if (done) moving.delete(entry);
      }
      follow.current?.();
      if (map?.getLayer("bus-vehicles")) map.triggerRepaint();
      if (moving.size) frame = requestAnimationFrame(draw);
    }
    draw(now);
    function preferenceChanged() {
      if (!reduced.matches) return;
      cancelAnimationFrame(frame);
      for (const entry of fleet.current.values()) {
        entry.frameTime = Infinity;
        entry.marker.setLngLat(position(entry.motion, Infinity));
      }
      follow.current?.();
      map?.triggerRepaint();
    }
    reduced.addEventListener("change", preferenceChanged);
    return () => {
      reduced.removeEventListener("change", preferenceChanged);
      for (const timer of expiries) window.clearTimeout(timer);
      cancelAnimationFrame(frame);
    };
  }, [
    map,
    visible,
    props.buses,
    props.appearances,
    props.clockOffset,
    preview,
    inspectBus,
    immersive,
    follow,
  ]);
  useEffect(() => {
    if (!inspectBus && keyboardBus.current) {
      fleet.current
        .get(keyboardBus.current)
        ?.marker.getElement()
        .focus({ preventScroll: true });
      keyboardBus.current = null;
    }
  }, [inspectBus]);
  const showModels =
    !preview &&
    props.buses.some((b) =>
      visible.some((r) => r.id === b.route && r.patterns[b.pattern]),
    );
  // Start the chunk during the tilt. Selection must not tear down the
  // renderer. Its geometry and context state serve every subsequent tap.
  useEffect(() => {
    if (inspectBus && showModels) void import("./busLayer").catch(() => {});
  }, [inspectBus, showModels]);
  useEffect(() => {
    if (!map || preview) return;
    let cancelled = false,
      loading = false;
    const attach = () => {
      if (
        cancelled ||
        loading ||
        map.getZoom() < entryZoom ||
        (!showModels && !nearLivingston(map.getCenter())) ||
        !map.getLayer("path") ||
        map.getLayer("bus-vehicles")
      )
        return;
      loading = true;
      void import("./busLayer")
        .then(({ busLayer }) => {
          if (
            !cancelled &&
            map.getZoom() >= entryZoom &&
            map.getLayer("path") &&
            !map.getLayer("bus-vehicles")
          ) {
            const { vehicles, groundLayer } = busLayer(fleet.current, dark);
            map.addLayer(vehicles);
            map.addLayer(groundLayer, "building-relief");
          }
        })
        .catch(() => {
          // A blocked graphics chunk must never take the existing pins down.
          cancelled = true;
        })
        .finally(() => {
          loading = false;
        });
    };
    map.on("moveend", attach);
    map.on("style.load", attach);
    attach();
    return () => {
      cancelled = true;
      map.off("moveend", attach);
      map.off("style.load", attach);
      if (map.getLayer("rulive-ground")) map.removeLayer("rulive-ground");
      if (map.getLayer("bus-vehicles")) map.removeLayer("bus-vehicles");
    };
  }, [map, showModels, dark, preview]);
  useEffect(() => {
    if (!map || !user || immersive) return;
    const el = document.createElement("div");
    el.className = "gps";
    const pin = new Marker({ element: el }).setLngLat(user).addTo(map);
    return () => {
      pin.remove();
    };
  }, [map, user, immersive]);
  return (
    <>
      <div ref={host} className="map" />
      {inspectBus && onExitBus && (
        <div className="bus-controls">
          <button
            aria-label="Exit bus view"
            onClick={onExitBus}
            autoFocus={!!keyboardBus.current}
          >
            <X size={25} strokeWidth={2.4} />
          </button>
          <button
            aria-label="Point map north"
            onClick={() => north.current?.()}
          >
            <span ref={compass} className="bus-compass" aria-hidden="true">
              N
            </span>
          </button>
          {detached && selectedPattern !== undefined && (
            <button
              className="bus-recenter"
              onClick={recenter}
              aria-label="Follow bus"
            >
              <LocateFixed size={23} />
            </button>
          )}
        </div>
      )}
      <div className="credits">
        <a href="https://openfreemap.org/">OpenFreeMap</a> ·{" "}
        <a href="https://openmaptiles.org/">OpenMapTiles</a> ·{" "}
        <a href="https://www.openstreetmap.org/copyright">© OpenStreetMap</a> ·{" "}
        <a href="https://rutgers.tripshot.com/">TripShot</a> ·{" "}
        <a href="https://www.openstreetmap.org/fixthemap">Fix map</a>
      </div>
      {error && (
        <div className="mapError">Map unavailable · Arrivals still work</div>
      )}
    </>
  );
}
