// Exercise the actual packaged UI with either SSE or its capacity fallback.
import assert from "node:assert/strict";
import { chromium, webkit, expect } from "@playwright/test";
import { demoOrigin } from "./demo-origin.mjs";
const url = demoOrigin();
const saturated = process.argv[2] === "--at-capacity";
const gps = await (
  await fetch(url + "/api/vehicles", {
    redirect: "error",
    signal: AbortSignal.timeout(8000),
  })
).json();
assert.equal(gps.version, "synthetic");
for (const engine of [chromium, webkit]) {
  const browser = await engine.launch(
    engine === chromium
      ? {
          executablePath: process.env.CHROME_PATH,
          args: ["--enable-unsafe-swiftshader"],
        }
      : { executablePath: process.env.WEBKIT_PATH },
  );
  try {
    const page = await browser.newPage({
      viewport: { width: 390, height: 844 },
      isMobile: true,
      hasTouch: true,
      colorScheme: "light",
    });
    let streamRequested = false;
    page.on("request", (req) => {
      if (req.url().startsWith(url + "/api/events?")) streamRequested = true;
    });
    // WebKit surfaces an EventSource 503 as a cancellation without an HTTP status.
    // Verify the edge's actual status separately, then assert browser behavior.
    if (saturated) {
      const probe = await fetch(url + "/api/events?stop=10000", {
        signal: AbortSignal.timeout(4000),
      });
      await probe.body?.cancel();
      assert.equal(probe.status, 503);
    }
    const errors = [],
      responses = [];
    page.on("pageerror", (err) => errors.push(err.message));
    page.on("response", (res) => {
      if (res.url().startsWith(url + "/api/"))
        responses.push(new URL(res.url()).pathname + " " + res.status());
    });
    const button = (name) => page.getByRole("button", { name, exact: true });
    const start = performance.now();
    await page.goto(url, { waitUntil: "domcontentloaded" });
    await expect(button("DEMO")).toBeVisible();
    await expect(button("LX")).toBeVisible();
    const routesMs = Math.round(performance.now() - start);
    await expect(page.locator(".compact .eta")).toHaveCount(0);
    await button("LX").tap();
    await expect(button("LX")).toHaveAttribute("aria-pressed", "true");
    await expect(page.locator(".eta")).toHaveText(/min|Due/);
    await button("View all arrivals").tap();
    await expect(page.getByText("Simulated", { exact: true })).toBeVisible();
    await button("Appearance").tap();
    await button("Dark").tap();
    await expect(page.locator("main")).toHaveAttribute("data-dark", "true");
    await button("DEMO").tap();
    await expect(page.getByText(/Synthetic test data/)).toBeVisible();
    await expect(page.getByText("LIVE", { exact: true })).toHaveCount(0);
    assert.ok(streamRequested);
    if (saturated) {
      assert.ok(!responses.includes("/api/events 200"));
      assert.ok(
        responses.includes("/api/vehicles 200") &&
          responses.includes("/api/arrivals 200"),
      );
    } else assert.ok(responses.includes("/api/events 200"));
    assert.deepEqual(errors, []);
    console.log(JSON.stringify({ engine: engine.name(), routesMs, responses }));
  } finally {
    await browser.close();
  }
}
