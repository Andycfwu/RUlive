import network from "../../gtfs.json";
import { readFeed } from "../../../server/snapshot.mjs";
import { compactFeed } from "../../../core/planningFeed";
export const dynamic = "force-dynamic";
const stops = new Map(network.stops.map((s, i) => [s.id, i]));
const headers = { "Cache-Control": "private, no-store" };
function unavailable(): never {
  throw Error("No shared predictions");
}
// Read the existing versioned snapshot only, even in local development.
// No user coordinates, destinations, preferences or open-ended proxy.
async function snapshot() {
  const board = await readFeed("arrivals", unavailable);
  return JSON.stringify(compactFeed(board, network.sha256, stops));
}
let pending: Promise<string> | undefined,
  until = 0;
export async function GET(request: Request) {
  if (new URL(request.url).search || network.sha256 === "synthetic")
    return new Response(null, { status: 400, headers });
  try {
    if (!pending || until <= Date.now()) {
      until = Date.now() + 1000;
      pending = snapshot();
    }
    return new Response(await pending, {
      headers: { ...headers, "Content-Type": "application/json" },
    });
  } catch {
    return new Response(null, { status: 503, headers });
  }
}
