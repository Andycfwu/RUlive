import { DatabaseSync } from "node:sqlite";
import { fresh, type ObserveFeed } from "../core/realtime.ts";

export const fleetPath = process.env.TRANSIT_FLEET_DB || ".gtfs/fleet.sqlite";

// Keep only the identity crosswalk. No coordinates, trips, or rider data.
// Multiple labels per tracker (and vice versa) must remain distinguishable.
function open(path: string) {
  const db = new DatabaseSync(path);
  try {
    db.exec(`CREATE TABLE IF NOT EXISTS fleet (
      id TEXT NOT NULL, label TEXT NOT NULL, first_seen INTEGER NOT NULL,
      gps INTEGER, eta INTEGER, PRIMARY KEY(id, label)
    ) WITHOUT ROWID`);
    const write = db.prepare(`INSERT INTO fleet VALUES (?, ?, ?, ?, ?)
      ON CONFLICT(id, label) DO UPDATE SET
      gps = CASE WHEN excluded.gps > coalesce(gps,0) THEN excluded.gps ELSE gps END,
      eta = CASE WHEN excluded.eta > coalesce(eta,0) THEN excluded.eta ELSE eta END
      WHERE excluded.gps > coalesce(gps,0) OR excluded.eta > coalesce(eta,0)`);
    return { db, write };
  } catch (error) {
    db.close();
    throw error;
  }
}

export function createFleet(path = fleetPath) {
  let store: ReturnType<typeof open> | undefined;
  let status = "pending";
  const close = () => {
    store?.db.close();
    store = undefined;
  };
  const observe: ObserveFeed = ({ entity, timestamp }, now) => {
    try {
      store ??= open(path);
      const { db, write } = store;
      db.exec("BEGIN");
      for (const item of entity) {
        const row = item.vehicle ?? item.tripUpdate;
        const id = row?.vehicle?.id?.trim();
        const label = row?.vehicle?.label?.trim();
        if (
          item.isDeleted ||
          !row ||
          !id ||
          !label ||
          !/^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i.test(id) ||
          !/^\d{1,6}[A-Za-z]?$/.test(label) ||
          row.trip?.scheduleRelationship === 3
        )
          continue;
        const time = Object.hasOwn(row, "timestamp")
          ? Number(row.timestamp)
          : timestamp;
        if (!fresh(time, now)) continue;
        write.run(
          id.toLowerCase(),
          label.toUpperCase(),
          time,
          item.vehicle ? time : null,
          item.vehicle ? null : time,
        );
      }
      db.exec("COMMIT");
      status = "ok";
    } catch {
      // Closing rolls back unfinished transactions. Retry on the next feed,
      // independently of the provider's retry clock.
      close();
      if (status !== "unavailable") console.warn("Fleet registry unavailable");
      status = "unavailable";
    }
  };
  return { observe, close, status: () => status };
}

export function readFleet(path = fleetPath) {
  const db = new DatabaseSync(path, { readOnly: true });
  try {
    return db
      .prepare(
        `SELECT *,
      (count(*) OVER (PARTITION BY id) > 1 OR
       count(*) OVER (PARTITION BY label) > 1) AS needs_review
      FROM fleet ORDER BY label, id`,
      )
      .all();
  } finally {
    db.close();
  }
}

if (import.meta.main) console.table(readFleet());
