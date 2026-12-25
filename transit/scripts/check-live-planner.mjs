// Operator smoke test through the private tunnel. Only read existing shared data.
// Use disposable browser profiles and a fixed origin, without requesting GPS.
import assert from "node:assert/strict";
import { chromium, webkit, expect } from "@playwright/test";
import { demoOrigin } from "./demo-origin.mjs";

const origin = demoOrigin();
const digest = process.argv[2];
assert.match(
  digest ?? "",
  /^[a-f0-9]{64}$/,
  "Expected reviewed schedule digest",
);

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
      colorScheme: engine === chromium ? "light" : "dark",
    });
    page.setDefaultTimeout(15000);
    const errors = [];
    page.on("pageerror", (e) => errors.push(e.message));
    await page.addInitScript(() =>
      localStorage.setItem("auto-location", "off"),
    );
    const tap = (name) => page.getByRole("button", { name, exact: true }).tap();
    const assets = new Set();
    page.on("request", (req) => {
      const url = new URL(req.url());
      if (
        url.origin === origin &&
        ["/api/planning", "/walking-v1.json", "/timetable-v1.json"].includes(
          url.pathname,
        )
      )
        assets.add(url.pathname);
    });
    await page.goto(origin, { waitUntil: "domcontentloaded" });
    // Wait for the client-only map before tapping server-rendered controls.
    await page.locator(".map").waitFor({ state: "attached" });
    await expect(
      page.getByRole("button", { name: "Search stops and routes" }),
    ).toBeVisible();
    assert.equal(assets.size, 0);
    const responses = [
      "/walking-v1.json",
      "/timetable-v1.json",
      "/api/planning",
    ].map((path) => page.waitForResponse(origin + path));
    await tap("Search stops and routes");
    await tap("Plan a trip");
    await page.getByPlaceholder("Stop, building or campus").fill("Scott Hall");
    await page
      .locator(".journey .row")
      .filter({ hasText: "Scott Hall" })
      .first()
      .tap();
    const [walk, table, feed] = await Promise.all(responses);
    for (const r of [walk, table, feed]) assert.equal(r.status(), 200, r.url());
    const network = await walk.json(),
      timetable = await table.json(),
      data = await feed.json();
    assert.equal(new Set(network.buildings.map((b) => b.campus)).size, 5);
    assert.equal(timetable.version, digest);
    assert.equal(data.version, digest);
    const age = Date.now() / 1000 - data.timestamp;
    assert.ok(age >= -15 && age < 90);
    await expect(page.locator(".journey")).toContainText(
      "TripShot updates where available",
    );
    const card = page.locator(".ride-card").first();
    await expect(card).toBeVisible();
    console.log(
      engine.name(),
      network.buildings.length,
      "buildings,",
      timetable.runs.length,
      "trips,",
      data.updates.length,
      "prediction groups,",
      await card.locator("h2").innerText(),
    );
    await tap("Save trip");
    await expect(
      page.getByRole("button", { name: "Trip saved", exact: true }),
    ).toBeVisible();
    await card.locator(".map-button").tap();
    await expect(page.locator(".trip-map .summary")).toContainText(
      "Scott Hall",
    );
    if (engine === chromium)
      await expect(page.locator(".trip-marker")).toHaveCount(2);
    await tap("Trip details");
    await tap("Close");
    await page.reload({ waitUntil: "domcontentloaded" });
    await page.locator(".map").waitFor({ state: "attached" });
    await tap("Search stops and routes");
    await tap("Saved trips and classes");
    await expect(page.locator(".saved-panel")).toContainText("Scott Hall");
    assert.deepEqual(errors, []);
  } finally {
    await browser.close();
  }
}
