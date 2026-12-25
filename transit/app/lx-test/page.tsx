"use client";

import { useEffect, useState } from "react";
import MapView from "../MapView";
import { fleetAppearance } from "../fleet";
import { pathFor } from "../geometry";
import { routes, distance, stops } from "../network";
import { sampleRoute } from "../motion";

const visible = routes.filter((r) => r.id === "LX");
// Keep the original 2742 reference isolated from live vehicle identities.
const examples = fleetAppearance([
  {
    id: "lx-test",
    label: "2742",
  },
]);
const path = visible.length ? pathFor(visible[0].patterns[0].path) : [];
const plaza = stops.findIndex((s) => s.id === "10071");
const origin =
  plaza < 0
    ? 0
    : path.reduce(
        (best, p, i) =>
          distance(p, stops[plaza].point) <
          distance(path[best], stops[plaza].point)
            ? i
            : best,
        0,
      );

// Local reports only. Never subscribe to live transit or request rider location.
export default function LXTest() {
  const [step, setStep] = useState(0);
  const [focus, setFocus] = useState(0);
  const [dark, setDark] = useState(false);
  useEffect(() => {
    setDark(matchMedia("(prefers-color-scheme: dark)").matches);
    const timer = setInterval(() => {
      if (!document.hidden) setStep((n) => n + 1);
    }, 550);
    return () => clearInterval(timer);
  }, []);
  if (!path.length) return <p>LX test unavailable</p>;
  const follow = () => setFocus((n) => n + 1);
  const bus = {
    id: "lx-test",
    label: "Simulation",
    route: "LX",
    pattern: 0,
    point: sampleRoute(path, origin, step * 5 - 100),
    time: step * 0.55,
  };
  return (
    <main data-dark={dark}>
      <MapView
        visible={visible}
        dark={dark}
        stop={Math.max(0, plaza)}
        user={null}
        buses={[bus]}
        appearances={examples}
        clockOffset={0}
        focus={focus}
        inspectBus={step >= 2 || focus ? bus.id : null}
        onBus={follow}
        onStop={() => {}}
      />
      <header
        className="flex items-center justify-between"
        style={{ zIndex: 6 }}
      >
        <button className="area" onClick={follow}>
          LX simulation · Follow
        </button>
        <button className="area" onClick={() => setDark(!dark)}>
          {dark ? "Light" : "Dark"}
        </button>
      </header>
    </main>
  );
}
