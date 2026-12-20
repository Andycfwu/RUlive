import { validStop } from "../../../server/stop.mjs";
// Fixed loopback target. Never expose Redis or forward browser credentials.
export const dynamic = "force-dynamic";
export async function GET(request: Request) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 2000);
  try {
    // Only the isolated benchmark server opts into the synthetic API.
    const port = process.env.TRANSIT_LOAD_TEST === "1" ? 4196 : 4191;
    const query = new URL(request.url).searchParams;
    const stop = query.get("stop");
    if (!validStop(stop) || query.size > Number(stop !== null))
      return new Response(null, { status: 400 });
    const suffix = stop ? "?stop=" + encodeURIComponent(stop) : "";
    const upstream = await fetch(
      `http://127.0.0.1:${port}/v1/events${suffix}`,
      {
        cache: "no-store",
        redirect: "error",
        signal: AbortSignal.any([request.signal, controller.signal]),
      },
    );
    if (
      upstream.ok &&
      upstream.body &&
      upstream.headers.get("content-type")?.startsWith("text/event-stream")
    ) {
      // A worker restart ends the stream normally for EventSource. Keep
      // browser cancellation and backpressure connected to the upstream.
      const reader = upstream.body.getReader();
      const body = new ReadableStream({
        async pull(output) {
          const chunk = await reader.read().catch(() => null);
          if (!chunk || chunk.done) output.close();
          else output.enqueue(chunk.value);
        },
        cancel() {
          return reader.cancel().catch(() => {});
        },
      });
      return new Response(body, {
        headers: {
          "Content-Type": "text/event-stream; charset=utf-8",
          "Cache-Control": "no-store, no-transform",
          "X-Accel-Buffering": "no",
        },
      });
    }
    await upstream.body?.cancel();
  } catch {
    // Missing local backend is supported. Browsers switch to the polling routes.
  } finally {
    clearTimeout(timer);
  }
  return new Response(null, {
    status: 503,
    headers: { "Cache-Control": "no-store" },
  });
}
