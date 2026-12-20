import { createServer, type ServerResponse } from "node:http";
import network from "../app/gtfs.json" with { type: "json" };
import { createState } from "./state.ts";
import { createMonitor } from "../core/monitor.ts";

import { atStop, patch } from "../core/patch.ts";
import type { ResponseData } from "../core/contracts.ts";
type Board = ResponseData<"arrivals"> | null;
const frame = (event: string, data: unknown) =>
  "event: " + event + "\ndata: " + JSON.stringify(data) + "\n\n";

export async function createApi(
  url: string,
  version = network.sha256,
  limit = Number(process.env.TRANSIT_STREAM_LIMIT ?? 1000),
) {
  if (!Number.isSafeInteger(limit) || limit < 1 || limit > 10000)
    throw Error("Invalid TRANSIT_STREAM_LIMIT");
  const monitor = createMonitor("api");
  const streams = new Map<
    ServerResponse,
    { stop: string | null; board: Board }
  >();
  const stops = new Set(network.stops.map((s) => s.id));
  function send(res: ServerResponse, message: string) {
    if (res.writableLength > 1024 * 1024) {
      monitor.stream("slow_drop");
      res.destroy();
    } else res.write(message);
  }
  function boards(data: Board) {
    // Filter once per distinct stop. Reuse encoded deltas for viewers with
    // the same previous board object. New subscribers get their own baseline.
    const scoped = new Map<string | null, Board>();
    const encoded = new Map<NonNullable<Board>, string>();
    for (const [res, state] of streams) {
      if (!scoped.has(state.stop))
        scoped.set(state.stop, atStop(data, state.stop));
      const next = scoped.get(state.stop)!;
      const prev = state.board;
      if (state.stop && prev && next && next.timestamp > prev.timestamp) {
        let message = encoded.get(prev);
        if (!message) {
          message = frame("patch", patch(prev, next));
          encoded.set(prev, message);
        }
        send(res, message);
      } else send(res, frame("arrivals", next));
      state.board = next;
    }
  }

  function broadcast(message: string) {
    for (const res of streams.keys()) send(res, message);
  }
  const state = createState(
    url,
    version,
    (name, data) => {
      if (streams.size) {
        monitor.stream(name);
        if (name === "arrivals") boards(data as Board);
        else broadcast(frame(name, data));
      }
    },
    monitor,
  );
  await state.sync();
  const reconcile = setInterval(() => void state.sync(), 5000);
  const heartbeat = setInterval(
    () => broadcast(frame("heartbeat", Date.now() / 1000)),
    15000,
  );
  const server = createServer((req, res) => {
    res.setHeader("Cache-Control", "no-store, no-transform");
    function json(status: number, data: unknown) {
      res.writeHead(status, { "Content-Type": "application/json" });
      res.end(JSON.stringify(data));
    }
    if (
      req.headers.host !== "127.0.0.1:" + req.socket.localPort &&
      req.headers.host !== "localhost:" + req.socket.localPort
    )
      return json(403, { error: "Local access only" });
    if (req.method !== "GET") {
      res.setHeader("Allow", "GET");
      return json(405, { error: "GET required" });
    }
    const [path, query] = (req.url ?? "").split("?");
    const stop = new URLSearchParams(query).get("stop");
    if (
      stop !== null &&
      !(version === "synthetic"
        ? /^100(?:[01]\d|2[0-6])$/.test(stop)
        : stops.has(stop))
    )
      return json(400, { error: "Unknown stop" });
    switch (path) {
      case "/live":
        return json(200, { live: true });
      case "/metrics": {
        const snap = state.snapshot();
        monitor.report(
          "buses",
          snap.buses?.timestamp ?? null,
          snap.buses?.buses.length ?? null,
        );
        monitor.report(
          "arrivals",
          snap.arrivals?.timestamp ?? null,
          snap.arrivals?.arrivals.length ?? null,
        );
        void monitor.metrics(res, state.health().ok, streams.size);
        return;
      }
      case "/health": {
        const health = state.health();
        return json(health.ok ? 200 : 503, {
          ...health,
          version,
          clients: streams.size,
        });
      }
      case "/v1/snapshot": {
        const finish = monitor.start("snapshot", "all");
        const snapshot = state.snapshot();
        const ok = Boolean(snapshot.buses || snapshot.arrivals);
        json(ok ? 200 : 503, snapshot);
        finish(ok);
        return;
      }
      case "/v1/events": {
        if (streams.size >= limit) {
          res.setHeader("Retry-After", "15");
          return json(503, { error: "Stream capacity reached" });
        }
        res.writeHead(200, {
          "Content-Type": "text/event-stream; charset=utf-8",
          "X-Accel-Buffering": "no",
        });
        const snapshot = state.snapshot();
        snapshot.arrivals = atStop(snapshot.arrivals, stop);
        streams.set(res, { stop, board: snapshot.arrivals });
        monitor.stream("open");
        res.once("close", () => {
          streams.delete(res);
          monitor.stream("close");
        });
        res.write("retry: 3000\n" + frame("snapshot", snapshot));
        return;
      }
      default:
        return json(404, { error: "Unknown route" });
    }
  });
  return {
    server,
    close() {
      clearInterval(reconcile);
      clearInterval(heartbeat);
      state.close();
      server.close();
      server.closeAllConnections();
    },
  };
}
