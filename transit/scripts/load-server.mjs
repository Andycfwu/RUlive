// Spawned only by bench-load. Neither listener accepts traffic from the LAN.
import { createServer } from "node:http";
import { once } from "node:events";
if (!process.send || process.env.TRANSIT_LOAD_TEST !== "1")
  throw Error("Run npm run bench:load");
const host = "127.0.0.1";
process.on("disconnect", () => process.exit());
if (process.argv[2] === "api") {
  const { createApi } = await import("../api/server.ts");
  const api = await createApi(process.env.TRANSIT_REDIS_URL, "synthetic");
  api.server.listen(4196, host);
  await once(api.server, "listening");
  process.send(4196);
} else {
  const { default: next } = await import("next");
  const app = next({ dev: false, hostname: host });
  await app.prepare();
  const handle = app.getRequestHandler();
  const server = createServer((req, res) => {
    if (req.method === "GET" && req.url?.startsWith("/api/events?stop="))
      return handle(req, res);
    res.writeHead(404).end();
  });
  server.listen(0, host);
  await once(server, "listening");
  process.send(server.address().port);
}
