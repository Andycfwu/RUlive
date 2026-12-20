// Destructive to the disposable demo only. Never target a configurable URL.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { setTimeout as sleep } from "node:timers/promises";
import { chromium } from "playwright";
const base = "http://127.0.0.1:4189";
function docker(...args) {
  return execFileSync("docker", args, {
    encoding: "utf8",
    timeout: 30000,
  }).trim();
}
assert.ok(
  !process.env.DOCKER_HOST &&
    docker(
      "context",
      "inspect",
      "--format",
      "{{.Endpoints.docker.Host}}",
    ).startsWith("unix://"),
  "Local Docker only",
);
const compose = (...args) =>
  docker("compose", "-p", "rulive-transit", "-f", "compose.yaml", ...args);
const ids = compose("ps", "-q").split("\n");
assert.equal(ids.length, 5);
const containers = JSON.parse(docker("inspect", ...ids));
const byName = new Map(
  containers.map((c) => [c.Config.Labels["com.docker.compose.service"], c]),
);
for (const name of ["web", "worker", "api"]) {
  const c = byName.get(name);
  assert.equal(c.Config.Image, "rulive-transit:synthetic");
  assert.equal(c.Image, byName.get("web").Image);
  assert.equal(
    docker("exec", c.Id, "node", "-p", "require('./app/gtfs.json').sha256"),
    "synthetic",
  );
}
assert.ok(
  byName.get("redis").Config.Image.startsWith("redis:7.4-alpine@sha256:"),
);
assert.equal(
  byName
    .get("redis")
    .Mounts.some((m) => m.Type === "volume" || m.Type === "bind"),
  false,
);
assert.equal(
  byName.get("edge").NetworkSettings.Ports["8080/tcp"][0].HostPort,
  "4189",
);
assert.equal(
  byName.get("edge").NetworkSettings.Ports["8080/tcp"][0].HostIp,
  "127.0.0.1",
);
function report() {
  const args = ["exec", byName.get("web").Id, "node", "scripts/monitor.mjs"];
  try {
    return JSON.parse(docker(...args));
  } catch (error) {
    if (error.status !== 1) throw error;
    return JSON.parse(error.stdout);
  }
}
async function until(label, predicate, ms = 40000) {
  const start = Date.now();
  do {
    if (await predicate()) {
      console.log(label, Date.now() - start, "ms");
      return;
    }
    await sleep(1000);
  } while (Date.now() - start < ms);
  throw Error("Timed out waiting for " + label);
}
async function outage(name, check) {
  const id = byName.get(name).Id;
  console.log("Stopping demo", name);
  try {
    docker("stop", "-t", "5", id);
    await check();
  } finally {
    docker("start", id);
  }
  await until(name + " recovered", () => report().ok);
}
const initial = report();
assert.ok(
  initial.ok &&
    initial.api.clients === 0 &&
    initial.worker.version === "synthetic",
);
const browser = await chromium.launch({
  executablePath: process.env.CHROME_PATH,
  args: ["--enable-unsafe-swiftshader"],
});
try {
  const page = await browser.newPage({
    viewport: { width: 390, height: 844 },
    isMobile: true,
    hasTouch: true,
  });
  let snapshots = 0,
    fallback = 0;
  page.on("response", (res) => {
    if (res.url().startsWith(base + "/api/events") && res.ok()) snapshots++;
    if (res.url() === base + "/api/vehicles" && res.status() === 503)
      fallback++;
  });
  await page.goto(base);
  await page.getByRole("button", { name: "DEMO", exact: true }).waitFor();
  await page.getByRole("button", { name: "LX", exact: true }).tap();
  const eta = page.locator(".eta");
  const visible = async () =>
    /min|Due/.test(await eta.innerText({ timeout: 3000 }));
  await until("Initial ETA", visible);
  await outage("redis", async () => {
    await until("Redis degradation", () => report().api?.redis === false);
  });
  const previous = snapshots;
  await outage("api", async () => {
    await until(
      "Browser fallback returned unavailable",
      () => fallback > 0,
      12000,
    );
  });
  await until(
    "Browser streaming again",
    () => snapshots > previous && report().api.clients === 1 && visible(),
    65000,
  );
  await outage("worker", async () => {
    await until(
      "Expired GPS and ETA removed",
      async () => {
        const r = report();
        if (!r.api || r.api.buses !== null || r.api.arrivals !== null)
          return false;
        const gps = await fetch(base + "/api/vehicles");
        const board = await fetch(base + "/api/arrivals", {
          headers: { "x-transit-stop": "10000" },
        });
        return gps.status === 503 && board.status === 503 && !(await visible());
      },
      105000,
    );
  });
  await until("LX ETA returned without reloading", visible);
  assert.equal(await page.getByText("LIVE", { exact: true }).count(), 0);
} finally {
  await browser.close();
}
await until("Streams released", () => report().api.clients === 0);
console.log("PASS simulated outages and browser recovery");
