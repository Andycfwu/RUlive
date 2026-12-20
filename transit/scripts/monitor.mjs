// Read only local diagnostics. Never trigger a provider request from a probe.
import network from "../app/gtfs.json" with { type: "json" };

import { get } from "node:http";

// Fetch rejects port 4190. Use the native local HTTP client, with no redirects.
function probe(port) {
  return new Promise((resolve) => {
    const request = get(
      {
        hostname: "127.0.0.1",
        port,
        path: "/health",
        signal: AbortSignal.timeout(2000),
      },
      (res) => {
        res.on("error", () => resolve(null));
        if (res.statusCode !== 200 && res.statusCode !== 503) {
          res.resume();
          resolve(null);
          return;
        }
        let data = "";
        res.setEncoding("utf8");
        res.on("data", (chunk) => {
          data += chunk;
        });
        res.on("end", () => {
          try {
            resolve(JSON.parse(data));
          } catch {
            resolve(null);
          }
        });
      },
    );
    request.on("error", () => resolve(null));
  });
}
const [worker, api] = await Promise.all([probe(4190), probe(4191)]);
const problems = [];
for (const [service, report] of [
  ["worker", worker],
  ["api", api],
]) {
  if (!report) {
    problems.push(service + " unreachable");
    continue;
  }
  if (report.version !== network.sha256)
    problems.push(service + " schedule differs from local import");
  if (!report.ok) problems.push(service + " not ready");
}
if (worker?.buses?.redis === "disabled")
  problems.push("worker is running in memory-only mode");
const ok = !problems.length;
console.log(JSON.stringify({ ok, problems, worker, api }, null, 2));
if (!ok) process.exitCode = 1;
