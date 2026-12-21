"use client";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Bell, X } from "lucide-react";
import { horizon } from "../core/journey";
import {
  upcoming,
  relevant,
  leaveKey,
  leaveReminder,
  type Occurrence,
  type Reminder,
} from "../core/classes";
import type { Preferences } from "../core/preferences";
import type { Fix } from "../core/walking";
import { places, useWalking } from "./places";
import { usePlanner } from "./usePlanner";
import { useAdvice, type Source, type Session } from "./advice";
import { stops } from "./network";
import { changeText } from "./TripResults";

// The ID set is memory-only. Never keep a service-change or class history.
const shown = new Map<string, number>();
function Leave({
  event,
  source,
  session,
  push,
  remove,
}: {
  event: Occurrence;
  source: Source;
  session: Session;
  push: (r: Reminder) => void;
  remove: (key: string) => void;
}) {
  const { plan } = useAdvice(source, event.lesson, session, event.deadline);
  const reminder = leaveReminder(event, plan, session.now);
  const key = leaveKey(event);
  useEffect(() => {
    if (reminder) push(reminder);
    else remove(key);
  }, [key, reminder?.title, reminder?.text, push, remove]);
  return null;
}
type Props = {
  value: Preferences;
  fix: Fix | null;
  blocked: boolean;
  onOpen: (tab: "Classes" | "Alerts") => void;
};
export default function Alerts({ value, fix, blocked, onOpen }: Props) {
  const [check, setCheck] = useState(() => Date.now() / 1000);
  const [queue, setQueue] = useState<(Reminder & { expiry: number })[]>([]);
  const notify = useRef(value.notify);
  notify.current = value.notify;
  useEffect(() => {
    const checkClock = () => {
      if (!document.hidden) setCheck(Date.now() / 1000);
    };
    const id = setInterval(checkClock, 30000);
    document.addEventListener("visibilitychange", checkClock);
    return () => {
      clearInterval(id);
      document.removeEventListener("visibilitychange", checkClock);
    };
  }, []);
  const due = useMemo(
    () =>
      upcoming(
        value.classes.filter((c) => c.remind),
        check,
      ).filter((e) => e.deadline - check <= horizon && e.deadline > check),
    [value.classes, check],
  );
  const changes =
    value.changes &&
    value.stars.some((id) => id.startsWith("s:") || id.startsWith("r:"));
  const session = usePlanner(changes || !!due.length);
  const walking = useWalking(!!due.length);
  const items = useMemo(() => places(walking.router), [walking.router]);
  const source = { items, router: walking.router, fix };
  const { table, feed, now } = session;
  const push = useMemo(
    () => (r: Reminder) => {
      if (document.hidden) return;
      const at = Date.now() / 1000;
      for (const [key, expiry] of shown) if (at > expiry) shown.delete(key);
      if (shown.has(r.key)) {
        // A revised itinerary can change the route or estimate while the
        // original banner is visible. Never send a duplicate notification.
        if (r.key.startsWith("leave-"))
          setQueue((q) =>
            q.map((item) => (item.key === r.key ? { ...item, ...r } : item)),
          );
        return;
      }
      shown.set(r.key, at + 3 * 3600);
      setQueue((q) =>
        [...q.filter((x) => x.expiry > at), { ...r, expiry: at + 45 }].slice(
          -5,
        ),
      );
      try {
        if (
          notify.current &&
          typeof Notification !== "undefined" &&
          Notification.permission === "granted"
        )
          new Notification(r.title, { body: r.text, tag: r.key });
      } catch {
        /* The in-app message is available without a notification API. */
      }
    },
    [],
  );
  const remove = useCallback((key: string) => {
    setQueue((q) =>
      q.some((x) => x.key === key) ? q.filter((x) => x.key !== key) : q,
    );
  }, []);
  const serviceReminders = useMemo(() => {
    if (!changes || !table || !feed) return [];
    const current = table.service(now, now + horizon, now, feed);
    return relevant(current.changes, value.stars, stops).map((n) => ({
      key: ["service", n.trip, n.date, n.kind, n.sequence, n.stops[0]].join(
        "-",
      ),
      title: "Service change",
      text: changeText(n),
    }));
  }, [changes, feed, table, value.stars, now]);
  useEffect(() => {
    for (const message of serviceReminders) push(message);
  }, [serviceReminders, push]);
  const alert = queue.find(
    (q) =>
      q.expiry > Date.now() / 1000 &&
      (q.key.startsWith("service-")
        ? serviceReminders.some((m) => m.key === q.key)
        : due.some((e) => leaveKey(e) === q.key)),
  );
  const dismiss = () => {
    if (alert) remove(alert.key);
  };
  return (
    <>
      {walking.router &&
        due.map((event) => (
          <Leave
            key={event.lesson.id}
            {...{ event, source, session, push, remove }}
          />
        ))}
      {!blocked && alert && (
        <div className="notice alert-banner" role="status">
          <button
            onClick={() => {
              dismiss();
              onOpen(alert.key.startsWith("leave-") ? "Classes" : "Alerts");
            }}
          >
            <Bell size={19} />
            <span>
              <strong>{alert.title}</strong>
              <small className="block">{alert.text}</small>
            </span>
          </button>
          <button onClick={dismiss} aria-label="Dismiss reminder">
            <X size={19} />
          </button>
        </div>
      )}
    </>
  );
}
