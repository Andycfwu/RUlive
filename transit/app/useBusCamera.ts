import { useEffect, useRef, useState, type RefObject } from "react";
import type { Map as GLMap, MapLibreEvent } from "maplibre-gl";
import type { FleetPin } from "./busLayer";
import { roadPose } from "./motion";
import { easeHeading, turnDelta, viewingAngle, viewingZoom } from "./camera";
import { nearLivingston } from "./landmarks";

type CameraView = {
  center: ReturnType<GLMap["getCenter"]>;
  bearing: number;
  pitch: number;
  zoom: number;
  focus: number;
};

export function useBusCamera(
  map: GLMap | undefined,
  fleet: RefObject<Map<string, FleetPin>>,
  id: string | null | undefined,
  focus: number,
) {
  const previous = useRef<CameraView | null>(null);
  const follow = useRef<(() => void) | null>(null);
  const compass = useRef<HTMLSpanElement>(null);
  const north = useRef<(() => void) | null>(null);
  const [detached, setDetached] = useState(false);
  const [reset, setReset] = useState(0);
  useEffect(() => {
    if (!map || !id) return;
    const m = map;
    previous.current ??= {
      center: m.getCenter(),
      bearing: m.getBearing(),
      pitch: m.getPitch(),
      zoom: m.getZoom(),
      focus,
    };
    const reduced = matchMedia("(prefers-reduced-motion: reduce)");
    let paused = false,
      initialized = false,
      rotate = true,
      applying = false;
    let last = performance.now(),
      frame = 0;
    setDetached(false);
    m.touchZoomRotate.enable({ around: "center" });
    m.touchPitch.enable({ around: "center" });
    m.dragRotate.enable();
    const drawCompass = () => {
      if (compass.current)
        compass.current.style.transform = "rotate(" + -m.getBearing() + "deg)";
    };
    function pan(event: MapLibreEvent<MouseEvent | TouchEvent | undefined>) {
      const e = event.originalEvent;
      if (e && "touches" in e && e.touches.length > 1) return;
      paused = true;
      setDetached(true);
    }
    function orbit(event: MapLibreEvent<MouseEvent | TouchEvent | undefined>) {
      if (event.originalEvent) rotate = false;
    }
    // jumpTo stops MapLibre's input handlers. A GPS frame between the first
    // contact and dragstart would otherwise erase a pan, pinch or rotation.
    const surface = m.getCanvasContainer();
    const pointers = new Set<number>();
    let releasing = 0;
    function press(e: PointerEvent) {
      pointers.add(e.pointerId);
    }
    function release(e: PointerEvent) {
      if (!pointers.delete(e.pointerId) || pointers.size) return;
      resume();
    }
    function resume() {
      pointers.clear();
      cancelAnimationFrame(releasing);
      // Give MapLibre one frame to dispatch any queued camera gesture.
      releasing = requestAnimationFrame(() => {
        releasing = 0;
        schedule();
      });
    }
    function schedule() {
      if (frame || paused || applying || document.hidden) return;
      frame = requestAnimationFrame(() => {
        frame = 0;
        update();
      });
    }
    function update() {
      if (paused || pointers.size || releasing || document.hidden) return;
      const pin = fleet.current.get(id!);
      if (!pin) return;
      const center = pin.marker.getLngLat();
      const pose = pin.modelEligible && roadPose(pin.motion, pin.frameTime);
      const automatic = rotate && !reduced.matches && pose;
      const goal = automatic ? viewingAngle(automatic.bearing) : m.getBearing();
      if (!initialized) {
        initialized = true;
        const { clientWidth, clientHeight } = m.getContainer();
        const landmarks = nearLivingston(center);
        m.easeTo({
          center,
          bearing: goal,
          pitch: landmarks ? 53 : 48,
          zoom: viewingZoom(clientWidth, clientHeight, landmarks),
          duration: reduced.matches ? 0 : 550,
        });
        return;
      }
      if (m.isMoving()) return;
      const now = performance.now();
      const bearing = easeHeading(m.getBearing(), goal, now - last);
      last = now;
      const p = m.project(center);
      const canvas = m.getContainer();
      if (
        Math.hypot(
          p.x - canvas.clientWidth / 2,
          p.y - canvas.clientHeight / 2,
        ) > 0.25 ||
        Math.abs(turnDelta(m.getBearing(), bearing)) > 0.001
      ) {
        applying = true;
        m.jumpTo({ center, bearing });
        applying = false;
      }
      if (Math.abs(turnDelta(bearing, goal)) > 0.001) schedule();
    }
    north.current = () => {
      rotate = false;
      m.resetNorth({ duration: reduced.matches ? 0 : 350 });
    };
    follow.current = update;
    surface.addEventListener("pointerdown", press, true);
    window.addEventListener("pointerup", release, true);
    window.addEventListener("pointercancel", release, true);
    window.addEventListener("blur", resume);
    m.on("dragstart", pan);
    m.on("rotatestart", orbit);
    m.on("rotate", drawCompass);
    m.on("moveend", schedule);
    m.on("resize", schedule);
    document.addEventListener("visibilitychange", resume);
    drawCompass();
    update();
    return () => {
      cancelAnimationFrame(frame);
      follow.current = null;
      north.current = null;
      m.off("dragstart", pan);
      m.off("rotatestart", orbit);
      m.off("rotate", drawCompass);
      m.off("moveend", schedule);
      m.off("resize", schedule);
      surface.removeEventListener("pointerdown", press, true);
      window.removeEventListener("pointerup", release, true);
      window.removeEventListener("pointercancel", release, true);
      window.removeEventListener("blur", resume);
      document.removeEventListener("visibilitychange", resume);
      cancelAnimationFrame(releasing);
      m.touchZoomRotate.enable();
      m.touchPitch.enable();
      m.dragRotate.disable();
    };
  }, [map, fleet, id, focus, reset]);
  return {
    previous,
    follow,
    north,
    compass,
    detached,
    recenter: () => setReset((n) => n + 1),
  };
}
