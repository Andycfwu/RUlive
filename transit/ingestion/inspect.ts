import { createStore } from "./redis.ts";

// Independent consumer. Never fetches from the provider on a cache miss.
const store = createStore(
  process.env.TRANSIT_REDIS_URL || "redis://127.0.0.1:6391",
);
try {
  const [gps, eta] = await Promise.all([
    store.read("buses"),
    store.read("arrivals"),
  ]);
  console.log(
    JSON.stringify({
      buses: gps ? { timestamp: gps.timestamp, count: gps.buses.length } : null,
      arrivals: eta
        ? { timestamp: eta.timestamp, count: eta.arrivals.length }
        : null,
    }),
  );
  if (!gps || !eta) process.exitCode = 1;
} catch {
  console.error(
    "Shared transit state unavailable. Check Redis and the local schedule import.",
  );
  process.exitCode = 1;
} finally {
  store.close();
}
