// Run against a local production build. Never benchmark the provider.
import { chromium } from "@playwright/test";
import assert from "node:assert/strict";
const origin = new URL(process.env.TEST_URL || "http://127.0.0.1:4188").origin;
assert(["localhost", "127.0.0.1"].includes(new URL(origin).hostname));
const runs = Number(process.env.RUNS || 5);
assert(Number.isInteger(runs) && runs >= 1 && runs <= 20);
const browser = await chromium.launch({
  executablePath: process.env.CHROME_PATH,
  args: ["--enable-unsafe-swiftshader"],
});
const samples = [];
async function sample() {
  const context = await browser.newContext({
    viewport: { width: 390, height: 844 },
    deviceScaleFactor: 2,
    isMobile: true,
    hasTouch: true,
    reducedMotion: "no-preference",
  });
  try {
    const page = await context.newPage();
    const cdp = await context.newCDPSession(page);
    await cdp.send("Performance.enable");
    await cdp.send("Network.enable");
    await cdp.send("Network.setCacheDisabled", { cacheDisabled: true });
    await cdp.send("Emulation.setCPUThrottlingRate", { rate: 4 });
    await cdp.send("Network.emulateNetworkConditions", {
      offline: false,
      latency: 70,
      downloadThroughput: 625000,
      uploadThroughput: 250000,
    });
    const errors = [];
    page.on("pageerror", (e) => errors.push(e.message));
    const base = { timestamp: 1000, now: 1001 };
    await context.route("**/*", (r) => {
      const u = new URL(r.request().url());
      if (u.origin === origin) {
        if (u.pathname === "/api/events") return r.fulfill({ status: 503 });
        if (u.pathname === "/api/vehicles")
          return r.fulfill({
            json: {
              ...base,
              buses: ["LX", "B", "BL", "REXL"].map((route, i) => ({
                id: String(i),
                label: "sample" + i,
                route,
                pattern: 0,
                time: 1000,
                point: [-74.451, 40.505 + i * 0.004],
              })),
            },
          });
        if (u.pathname === "/api/arrivals")
          return r.fulfill({
            json: {
              ...base,
              arrivals: [1210, 1580].map((at, i) => ({
                at,
                route: "LX",
                trip: "sample" + i,
                pattern: 0,
                stop: "10071",
                time: 1000,
                id: String(i),
              })),
            },
          });
        if (!u.pathname.startsWith("/api/")) return r.continue();
      }
      // Preserve WebGL and our actual route geometry, exclude third-party tile latency.
      const headers = { "access-control-allow-origin": "*" };
      if (u.hostname === "tiles.openfreemap.org")
        return u.pathname === "/planet"
          ? r.fulfill({
              headers,
              json: {
                tilejson: "3.0.0",
                tiles: ["https://tiles.openfreemap.org/test/{z}/{x}/{y}.pbf"],
                maxzoom: 14,
              },
            })
          : r.fulfill({ headers, body: "", status: 204 });
      return r.abort();
    });
    await page.addInitScript(() => {
      // Freeze the service date only, keeping native resource timings and RAF.
      const RealDate = Date;
      const fixed = Date.parse("2026-12-18T17:00:00Z");
      window.Date = class extends RealDate {
        constructor(...args) {
          super(...(args.length ? args : [fixed + performance.now()]));
        }
        static now() {
          return Math.floor(fixed + performance.now());
        }
      };
      localStorage.setItem("auto-location", "off");
      const m = (window.bench = { cls: 0, lcpMs: 0, blockingMs: 0 });
      for (const type of [
        "layout-shift",
        "largest-contentful-paint",
        "longtask",
      ]) {
        new PerformanceObserver((list) => {
          for (const e of list.getEntries()) {
            if (type === "layout-shift" && !e.hadRecentInput) m.cls += e.value;
            if (type === "largest-contentful-paint") m.lcpMs = e.startTime;
            if (type === "longtask" && !m.clicked)
              m.blockingMs += Math.max(0, e.duration - 50);
          }
        }).observe({ type, buffered: true });
      }
      addEventListener(
        "click",
        () => {
          m.clicked = performance.now();
        },
        { capture: true, once: true },
      );
      function frame() {
        if (
          !m.routesMs &&
          document.querySelector(".chips button[style]")?.innerText === "LX"
        )
          m.routesMs = performance.now();
        if (
          !m.markersMs &&
          document.querySelector(".station") &&
          document.querySelectorAll(".bus").length === 4
        )
          m.markersMs = performance.now();
        if (
          m.clicked &&
          document.querySelector(".eta") &&
          document.querySelectorAll(".bus").length === 1
        ) {
          requestAnimationFrame(() => {
            m.isolateMs = performance.now() - m.clicked;
          });
        } else requestAnimationFrame(frame);
      }
      requestAnimationFrame(frame);
    });
    await page.goto(origin, { waitUntil: "domcontentloaded" });
    await page.waitForFunction(
      () => window.bench.markersMs && window.bench.routesMs,
    );
    await page.waitForTimeout(900);
    const lx = page.getByRole("button", { name: "LX", exact: true });
    assert((await page.locator(".chips").ariaSnapshot()).includes("REXL"));
    await lx.tap();
    await page.waitForFunction(() => window.bench.isolateMs);
    assert.equal(await page.locator(".eta").innerText(), "3 min");
    const values = await page.evaluate(() => {
      const js = performance
        .getEntriesByType("resource")
        .filter(
          (r) =>
            r.name.startsWith(location.origin + "/_next/") &&
            r.name.endsWith(".js"),
        );
      const { clicked, ...m } = window.bench;
      return {
        ...m,
        jsKiB: js.reduce((s, r) => s + r.encodedBodySize, 0) / 1024,
        decodedJsKiB: js.reduce((s, r) => s + r.decodedBodySize, 0) / 1024,
      };
    });
    assert(values.jsKiB > 0 && values.lcpMs > 0);
    const metrics = (await cdp.send("Performance.getMetrics")).metrics;
    values.heapMiB =
      metrics.find((m) => m.name === "JSHeapUsedSize").value / 1048576;
    if (process.env.IDLE) {
      await page.waitForTimeout(1200);
      const read = async () =>
        (await cdp.send("Performance.getMetrics")).metrics.find(
          (m) => m.name === "ScriptDuration",
        ).value;
      const a = await read();
      await page.waitForTimeout(6000);
      values.idleScriptMs = ((await read()) - a) * 1000;
    }
    assert.deepEqual(errors, []);
    return values;
  } finally {
    await context.close();
  }
}
try {
  for (let i = 0; i < runs; i++) {
    const row = await sample();
    samples.push(row);
    console.log(i + 1, JSON.stringify(row));
  }
  const median = Object.fromEntries(
    Object.keys(samples[0]).map((k) => {
      const xs = samples.map((s) => s[k]).sort((a, b) => a - b);
      return [
        k,
        Number(
          (
            (xs[Math.floor((runs - 1) / 2)] + xs[Math.floor(runs / 2)]) /
            2
          ).toFixed(3),
        ),
      ];
    }),
  );
  console.log(browser.version(), "median", JSON.stringify(median));
} finally {
  await browser.close();
}
