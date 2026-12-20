export function fixture(timestamp) {
  const ids = Array.from(
    { length: 30 },
    (_, i) => "synthetic-" + String(i).padStart(26, "0"),
  );
  const routes = ["LX", "B", "EE", "REXL", "F"];
  const buses = ids.map((id, i) => ({
    id,
    label: String(2000 + i),
    route: routes[i % 5],
    pattern: 0,
    point: [-74.45 + i / 10000, 40.51 + (timestamp % 60) / 10000],
    time: timestamp,
  }));
  const arrivals = Array.from({ length: 1500 }, (_, i) => {
    const { id, label, route } = buses[i % buses.length];
    return {
      route,
      pattern: 0,
      stop: String(10000 + (i % 27)),
      trip: "synthetic-trip-" + String(i).padStart(24, "0"),
      at: timestamp + 120 + i,
      time: timestamp,
      id,
      label,
    };
  });
  return { buses: { timestamp, buses }, arrivals: { timestamp, arrivals } };
}

export function p95(values) {
  const sorted = [...values].sort((a, b) => a - b);
  return sorted[Math.ceil(0.95 * sorted.length) - 1] ?? null;
}
export function passed(row) {
  return (
    row.snapshots === row.riders &&
    row.connected === row.riders &&
    row.updates === row.expected &&
    !row.errors &&
    row.remaining === 0 &&
    row.snapshotP95Ms !== null &&
    row.snapshotP95Ms < 2000 &&
    row.snapshotMaxMs < 2500 &&
    row.updateP95Ms !== null &&
    row.updateP95Ms < 1000
  );
}
