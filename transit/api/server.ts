import { createServer, type ServerResponse } from "node:http";
import network from "../app/gtfs.json" with { type: "json" };
import { createState } from "./state.ts";
import { createMonitor } from "../core/monitor.ts";

const frame = (event: string, data: unknown) =>
  "event: " + event + "\ndata: " + JSON.stringify(data) + "\n\n";

export async function createApi(url: string, version = network.sha256) {
  const monitor = createMonitor("api");
  const streams = new Set<ServerResponse>();
  function broadcast(message: string) {
    for (const res of streams) {
      // Bound queued output. EventSource reconnects with a new full snapshot.
      if (res.writableLength > 1024 * 1024) {
        monitor.stream("slow_drop");
        res.destroy();
      } else res.write(message);
    }
  }
  const state = createState(
    url,
    version,
    (name, data) => {
      if (streams.size) {
        monitor.stream(name);
        broadcast(frame(name, data));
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
    switch (req.url) {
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
        res.writeHead(200, {
          "Content-Type": "text/event-stream; charset=utf-8",
          "X-Accel-Buffering": "no",
        });
        streams.add(res);
        monitor.stream("open");
        res.once("close", () => {
          streams.delete(res);
          monitor.stream("close");
        });
        res.write("retry: 3000\n" + frame("snapshot", state.snapshot()));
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
