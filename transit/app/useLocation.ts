import { useEffect, useState } from "react";
import { locationIssue, type Point } from "./network";

type Fix = { point: Point; accuracy: number };
export function useLocation() {
  const [fix, setFix] = useState<Fix | null>(null);
  const [following, setFollowing] = useState(false);
  const [message, setMessage] = useState("");
  function stopTracking() {
    setFollowing(false);
    setFix(null);
    setMessage("");
  }
  function locate() {
    if (!window.isSecureContext || !navigator.geolocation) {
      setMessage("Location needs HTTPS. Choose a campus instead.");
      return;
    }
    setFollowing(true);
  }
  function toggleLocation() {
    try {
      localStorage.setItem("auto-location", following ? "off" : "on");
    } catch {}
    if (following) stopTracking();
    else locate();
  }
  useEffect(() => {
    let disabled = false;
    try {
      disabled =
        localStorage.getItem("auto-location") === "off" ||
        !!localStorage.getItem("gtfs-pin") ||
        localStorage.getItem("pin") !== null;
    } catch {}
    if (!disabled && window.isSecureContext && navigator.geolocation)
      setFollowing(true);
  }, []);
  useEffect(() => {
    if (!following) return;
    let watch: number | undefined;
    let generation = 0;
    function pause() {
      generation++;
      if (watch !== undefined) navigator.geolocation.clearWatch(watch);
      watch = undefined;
    }
    function resume() {
      pause();
      if (document.hidden) {
        setFix(null);
        return;
      }
      const token = generation;
      const fail = (error: GeolocationPositionError) => {
        if (token !== generation) return;
        setFix(null);
        if (error.code === 1) {
          setFollowing(false);
          setMessage("Location blocked. Choose a campus or stop.");
        } else setMessage("Location unavailable. Retrying…");
      };
      watch = navigator.geolocation.watchPosition(
        ({ coords }) => {
          if (token !== generation) return;
          const point: Point = [coords.longitude, coords.latitude];
          const issue = locationIssue(point, coords.accuracy);
          if (issue) {
            setFix(null);
            setMessage(issue);
            return;
          }
          setFix({ point, accuracy: coords.accuracy });
          setMessage("");
        },
        fail,
        { enableHighAccuracy: true, timeout: 12000, maximumAge: 15000 },
      );
    }
    resume();
    document.addEventListener("visibilitychange", resume);
    return () => {
      pause();
      document.removeEventListener("visibilitychange", resume);
    };
  }, [following]);
  useEffect(() => {
    if (message) {
      const t = setTimeout(() => setMessage(""), 4500);
      return () => clearTimeout(t);
    }
  }, [message]);
  return { fix, following, message, stopTracking, toggleLocation };
}
