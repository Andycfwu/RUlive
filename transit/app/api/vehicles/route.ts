import { createReader } from "../../../server/vehicles.mjs";
export const dynamic = "force-dynamic";
const read = createReader();
const headers = { "Cache-Control": "no-store" };
export async function GET() {
  try {
    return Response.json(await read(), { headers });
  } catch (error) {
    console.warn(
      "TripShot positions unavailable",
      error instanceof Error ? error.message : "unknown error",
    );
    return Response.json(
      { error: "Positions unavailable" },
      { status: 503, headers },
    );
  }
}
