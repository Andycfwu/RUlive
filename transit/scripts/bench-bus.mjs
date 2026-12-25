// Repeatable local stress sample. Reports are always fixtures. Optionally
// use the real basemap for a single-device comparison.
// Keep the real map projection, route shape, camera, model and motion code.
import { chromium, webkit } from "@playwright/test";
import assert from "node:assert/strict";
import { routes, stops, distance } from "../app/network.ts";
import { pathFor } from "../app/geometry.ts";
import { sampleRoute } from "../app/motion.ts";
import network from "../app/gtfs.json" with { type: "json" };
import { existsSync } from "node:fs";
import { neighborhood } from "../app/landmarks.ts";

const withTiles = process.env.BASEMAP === "openfreemap";
const staged = existsSync("public/rulive/" + neighborhood + ".bin");

const origin = new URL(process.env.TEST_URL || "http://127.0.0.1:4188");
assert(["127.0.0.1", "localhost"].includes(origin.hostname));
const line = pathFor(routes.find((r) => r.id === "LX").patterns[0].path);
const plaza = stops.find((s) => s.id === "10071").point;
const start = line.reduce(
  (i, p, j) => (distance(p, plaza) < distance(line[i], plaza) ? j : i),
  0,
);
const points = Array.from({ length: 18 }, (_, i) =>
  sampleRoute(line, start, i * 5 - 45),
);
const samples = [
  { browser: chromium, width: 390, height: 844, slowdown: 1, label: "4058" },
  { browser: chromium, width: 320, height: 568, slowdown: 4, label: "2501" },
  { browser: webkit, width: 390, height: 844, slowdown: 1, label: "12491" },
];
for (const { browser, width, height, slowdown, label } of samples) {
  const instance = await browser.launch(
    browser === chromium
      ? {
          executablePath: process.env.CHROME_PATH,
          args: ["--enable-unsafe-swiftshader"],
        }
      : { executablePath: process.env.WEBKIT_PATH },
  );
  try {
    const page = await instance.newPage({
      viewport: { width, height },
      deviceScaleFactor: 2,
      hasTouch: true,
      isMobile: true,
    });
    const errors = [];
    page.on("pageerror", (e) => errors.push(e.message));
    if (slowdown > 1) {
      const session = await page.context().newCDPSession(page);
      await session.send("Emulation.setCPUThrottlingRate", { rate: slowdown });
    }
    await page.route("**/*", (r) => {
      const url = new URL(r.request().url());
      if (url.origin === origin.origin && !url.pathname.startsWith("/api/"))
        return r.continue();
      if (url.hostname === "tiles.openfreemap.org") {
        if (withTiles) return r.continue();
        const headers = { "access-control-allow-origin": "*" };
        return url.pathname === "/planet"
          ? r.fulfill({
              headers,
              json: {
                tilejson: "3.0.0",
                tiles: ["https://tiles.openfreemap.org/test/{z}/{x}/{y}.pbf"],
                maxzoom: 14,
              },
            })
          : r.fulfill({ headers, status: 204, body: "" });
      }
      errors.push(url.pathname);
      return r.abort();
    });
    await page.clock.setFixedTime(new Date("2026-12-18T17:00:00Z"));
    await page.addInitScript(
      ({ points, label, version }) => {
        // Apartment A, pinned 14.5 exterior. Its 45,771 triangles are one
        // indexed draw. Count submissions separately from browser callbacks.
        window.facadeFrames = 0;
        const gl = WebGL2RenderingContext.prototype;
        const draw = gl.drawElements;
        gl.drawElements = function (mode, count, type, offset) {
          if (mode === this.TRIANGLES && count === 45771 * 3)
            window.facadeFrames++;
          return draw.call(this, mode, count, type, offset);
        };
        localStorage.setItem("auto-location", "off");
        window.EventSource = class extends EventTarget {
          constructor() {
            super();
            const send = (event, data) =>
              this.dispatchEvent(
                new MessageEvent(event, { data: JSON.stringify(data) }),
              );
            const gps = (i) => {
              const time = 1000 + i * 0.55;
              return {
                timestamp: time,
                now: time,
                buses: [
                  {
                    time,
                    point: points[i],
                    route: "LX",
                    pattern: 0,
                    id: "synthetic",
                    label,
                  },
                ],
              };
            };
            this.first = setTimeout(
              () =>
                send("snapshot", {
                  version,
                  buses: gps(0),
                  arrivals: { timestamp: 1000, now: 1000, arrivals: [] },
                }),
              10,
            );
            window.startRun = () => {
              let i = 0;
              this.timer = setInterval(() => {
                send("buses", gps(++i));
                if (i === points.length - 1) clearInterval(this.timer);
              }, 550);
            };
          }
          close() {
            clearTimeout(this.first);
            clearInterval(this.timer);
          }
        };
        addEventListener(
          "click",
          () => {
            window.tapped = performance.now();
          },
          { capture: true, once: true },
        );
      },
      { label, points, version: network.sha256 },
    );
    await page.goto(origin.href, { waitUntil: "domcontentloaded" });
    const pin = page.locator(".bus");
    await pin.tap();
    await page
      .locator("[data-bus-number]")
      .waitFor({ state: "attached", timeout: 15000 });
    const firstModelMs = await page.evaluate(() =>
      Math.round(performance.now() - window.tapped),
    );
    if (staged) {
      await page.waitForFunction(() => window.facadeFrames > 0, undefined, {
        timeout: 10000,
      });
    }
    const firstFacadeMs = staged
      ? await page.evaluate(() => Math.round(performance.now() - window.tapped))
      : null;
    await page.waitForTimeout(700);
    const values = await page.evaluate(async () => {
      const marker = document.querySelector(".bus");
      const transforms = new Set();
      const frames = [];
      const draws = window.facadeFrames;
      const start = performance.now();
      let last = start;
      window.startRun();
      await new Promise((resolve) => {
        function frame() {
          const now = performance.now();
          frames.push(now - last);
          last = now;
          transforms.add(marker.style.transform);
          if (now - start < 6000) requestAnimationFrame(frame);
          else resolve();
        }
        requestAnimationFrame(frame);
      });
      frames.sort((a, b) => a - b);
      return {
        variant: marker.dataset.busVariant,
        apartmentDraws: window.facadeFrames - draws,
        detail: document.querySelector("canvas").dataset.facades,
        rafPerSecond: Number(
          ((1000 * frames.length) / (last - start)).toFixed(1),
        ),
        p95Ms: Math.round(frames[Math.floor(frames.length * 0.95)]),
        gapsOver100Ms: frames.filter((f) => f > 100).length,
        moved: transforms.size > 1,
        canvases: document.querySelectorAll("canvas").length,
      };
    });
    assert.deepEqual(errors, []);
    assert.equal(values.canvases, 1);
    if (staged)
      assert.ok(
        values.apartmentDraws > 0,
        "No building submission during motion",
      );
    assert.ok(values.variant && values.variant !== "generic");
    // The pin may stay centered on every frame while its geographic position
    // changes. Check the underlying WebGL output during the moving run too.
    const before = await page.locator("canvas").screenshot();
    await page.waitForTimeout(720);
    const after = await page.locator("canvas").screenshot();
    assert.ok(!before.equals(after), "No visible camera or bus movement");
    console.log(
      JSON.stringify({
        browser: browser.name(),
        width,
        height,
        slowdown,
        withTiles,
        firstModelMs,
        firstFacadeMs,
        ...values,
      }),
    );
  } finally {
    await instance.close();
  }
}
