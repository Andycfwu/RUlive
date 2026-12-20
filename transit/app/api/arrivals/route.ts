import { validStop } from "../../../server/stop.mjs";
import { readFeed } from "../../../server/snapshot.mjs";
import { createReader } from "../../../server/arrivals.mjs";
export const dynamic = "force-dynamic";
const read = createReader();
const headers = { "Cache-Control": "no-store" };
export async function GET(request: Request) {
  try {
    const stop = request.headers.get("x-transit-stop");
    if (!validStop(stop)) return new Response(null, { status: 400, headers });
    const data = await readFeed("arrivals", read);
    return Response.json(
      stop
        ? {
            ...data,
            arrivals: data.arrivals.filter(
              (r: { stop: string }) => r.stop === stop,
            ),
          }
        : data,
      { headers },
    );
  } catch (error) {
    console.warn(
      "TripShot arrivals unavailable",
      error instanceof Error ? error.message : "unknown error",
    );
    return Response.json(
      { error: "Arrivals unavailable" },
      { status: 503, headers },
    );
  }
}
