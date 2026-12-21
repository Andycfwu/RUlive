import { useEffect, useState } from "react";
import {
  blank,
  readPreferences,
  sameTrip,
  validPair,
  type Pair,
  type Preferences,
} from "../core/preferences";

const key = "rulive-transit-local-v1";
export function useSaved() {
  const [value, setValue] = useState<Preferences>(blank);
  const [temporary, setTemporary] = useState(false);
  useEffect(() => {
    function load() {
      try {
        setValue(readPreferences(localStorage.getItem(key)));
      } catch {
        setTemporary(true);
      }
    }
    load();
    function sync(e: StorageEvent) {
      if (e.key === key || e.key === null) load();
    }
    window.addEventListener("storage", sync);
    return () => window.removeEventListener("storage", sync);
  }, []);
  function save(change: Partial<Preferences>) {
    const next = { ...value, ...change };
    setValue(next);
    try {
      localStorage.setItem(key, JSON.stringify(next));
      setTemporary(false);
    } catch {
      setTemporary(true);
    }
  }
  function toggle(id: string) {
    save({
      stars: value.stars.includes(id)
        ? value.stars.filter((k) => k !== id)
        : [id, ...value.stars],
    });
  }
  function trip(pair: Pair) {
    if (!validPair(pair)) return;
    const others = value.trips.filter((t) => !sameTrip(t, pair));
    save({
      trips:
        others.length === value.trips.length
          ? [{ from: pair.from, to: pair.to }, ...others]
          : others,
    });
  }
  return { value, temporary, save, toggle, trip };
}
export type SavedState = ReturnType<typeof useSaved>;
