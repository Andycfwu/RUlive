import network from "../app/gtfs.json" with { type: "json" };
const stops = new Set(network.stops.map((s) => s.id));
export function validStop(stop) {
  if (process.env.TRANSIT_LOAD_TEST === "1")
    return /^100(?:[01]\d|2[0-6])$/.test(stop);
  if (stop === null) return process.env.TRANSIT_SHARED_ONLY !== "1";
  return stops.has(stop);
}
