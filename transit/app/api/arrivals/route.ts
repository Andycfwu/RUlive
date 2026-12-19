import { createReader } from "../../../server/arrivals.mjs";
export const dynamic = "force-dynamic";
const read = createReader();
const headers = { "Cache-Control": "no-store" };
export async function GET() {
  try {
    return Response.json(await read(), { headers });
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
