import { test, expect } from "@playwright/test";
import { readFileSync, existsSync } from "node:fs";
import network from "../app/gtfs.json" with { type: "json" };
import { Timetable } from "../core/timetable.ts";
const hasMap = existsSync("public/walking-v1.json");

test.beforeEach(async ({ page }) => {
  await page.route("**/api/planning", (r) => r.fulfill({ status: 503 }));
  await page.route("**/api/events*", (r) => r.fulfill({ status: 503 }));
  await page.route("**/api/vehicles", (r) => r.fulfill({ status: 503 }));
  await page.route("**/api/arrivals", (r) => r.fulfill({ status: 503 }));
  await page.addInitScript(() => localStorage.setItem("auto-location", "off"));
  await page.clock.setFixedTime(new Date("2026-12-18T17:00:00Z"));
});
const button = (page, name) =>
  page.getByRole("button", { name, exact: typeof name === "string" });
test("walking loads on demand, survives map preview and leaves the tracker unchanged", async ({
  page,
  browserName,
}) => {
  test.skip(!hasMap, "Build the local walking index first");
  const errors = [];
  page.on("pageerror", (e) => {
    errors.push(e.message);
    console.error(e.stack ?? e.message);
  });
  page.on("console", (entry) => {
    if (
      entry.type() === "error" &&
      !/Failed to load resource/.test(entry.text())
    )
      console.error(entry.text().slice(0, 350));
  });
  let loads = 0;
  page.on("request", (r) => {
    if (r.url().includes("walking-v1.json")) loads++;
  });
  await page.goto("/");
  await expect(button(page, "LX")).toBeVisible();
  expect(loads).toBe(0);
  await button(page, "Search stops and routes").tap();
  await button(page, "Plan a trip").tap();
  await page
    .getByPlaceholder("Stop, building or campus")
    .fill("Livingston Student Center");
  await page
    .locator(".journey .row")
    .filter({ hasText: "Livingston Student Center" })
    .first()
    .tap();
  await expect(button(page, "Show walking route")).toBeVisible();
  await expect(page.getByLabel("Walking directions")).toContainText("223 m");
  await button(page, "Show walking route").tap();
  await expect(page.locator(".trip-map")).toBeVisible();
  if (browserName === "chromium")
    await expect(page.locator(".trip-marker")).toHaveCount(2);
  await button(page, "Trip details").tap();
  await button(page, "Swap endpoints").tap();
  await expect(button(page, /From Livingston Student Center/)).toBeVisible();
  await button(page, "Close").tap();
  await expect(page.locator(".compact .summary")).toHaveCount(0);
  await expect(page.locator(".trip-marker")).toHaveCount(0);
  expect(loads).toBe(1);
  expect(errors).toEqual([]);
});
test("building search and directions fit on a narrow screen", async ({
  page,
}) => {
  test.skip(!hasMap, "Build the local walking index first");
  await page.setViewportSize({ width: 320, height: 640 });
  await page.goto("/");
  await button(page, "Search stops and routes").tap();
  await page.getByPlaceholder("Search by name or campus").fill("rbs");
  await button(page, /Rutgers Business School/)
    .first()
    .tap();
  await expect(button(page, /To Rutgers Business School/)).toBeVisible();
  await expect(page.getByLabel("Walking directions")).toContainText(
    "Building access is approximate",
  );
  expect(
    await page
      .locator(".sheet")
      .evaluate((e) => e.scrollWidth <= e.clientWidth),
  ).toBe(true);
});
test("missing graph leaves stops, routes and tracker usable", async ({
  page,
}) => {
  await page.route("**/walking-v1.json", (r) => r.fulfill({ status: 404 }));
  await page.goto("/");
  await button(page, "Search stops and routes").tap();
  await button(page, "Plan a trip").tap();
  await expect(button(page, /Walking map unavailable/)).toBeVisible();
  await button(page, "Close").tap();
  await button(page, "LX").tap();
  await expect(page.locator(".summary")).toContainText("Livingston Plaza");
});

const hasPlanner = hasMap && existsSync("public/timetable-v1.json");
const instant = Date.parse("2026-12-18T17:00:00Z") / 1000;
const flightPlan = (page) =>
  page.getByLabel("LX to Scott Hall", { exact: true }).first();
async function destination(page, query = "Scott Hall") {
  await button(page, "Search stops and routes").tap();
  await button(page, "Plan a trip").tap();
  await page.getByPlaceholder("Stop, building or campus").fill(query);
  await page.locator(".journey .row").filter({ hasText: query }).first().tap();
}
function middayLX() {
  const table = new Timetable(
    JSON.parse(readFileSync("public/timetable-v1.json")),
    network.sha256,
    network.network,
    network.stops,
  );
  return table
    .service(instant, instant + 3600, instant)
    .runs.filter((r) => r.route === "LX" && r.calls[0].board > instant)
    .sort((a, b) => a.calls[0].board - b.calls[0].board);
}
test("walk, ride and walk to a building, then choose a class arrival time and preview the actual shape", async ({
  page,
  browserName,
}) => {
  test.skip(!hasPlanner, "Build local indexes first");
  await page.setViewportSize({ width: 320, height: 640 });
  await page.emulateMedia({ colorScheme: "dark" });
  await page.goto("/");
  await destination(page);
  const lx = flightPlan(page);
  await expect(lx).toContainText("Walk to Livingston Student Center");
  await expect(lx).toContainText("Get off at The Yard");
  await expect(lx).toContainText("Walk to Scott Hall");
  await expect(lx).toContainText("Scheduled boarding");
  await expect(page.locator(".journey")).toContainText("Schedule only");
  await lx.getByText("Show trip on map").tap();
  await expect(page.locator(".trip-map .summary")).toContainText(
    "LX to Scott Hall",
  );
  await expect(page.locator(".trip-map .summary")).toContainText(
    "Board at Livingston Student Center",
  );
  await expect(page.locator(".trip-change")).toHaveCount(0);
  if (browserName === "chromium")
    await expect(page.locator(".trip-marker")).toHaveCount(2);
  await button(page, "Trip details").tap();
  await button(page, "Arrive by").tap();
  await page.getByLabel("Trip time in New Jersey").fill("13:00");
  await expect(page.locator(".journey")).toContainText("Latest start");
  await expect(lx).toContainText(/Arrive 12:[0-5][0-9] PM|Arrive 1:00 PM/);
  expect(
    await page
      .locator(".sheet")
      .evaluate((e) => e.scrollWidth <= e.clientWidth),
  ).toBe(true);
  await page.getByLabel("Trip time in New Jersey").fill("10:00");
  await expect(page.locator(".journey")).toContainText("Choose a future date");
  await button(page, "Leave now").tap();
  await expect(lx).toBeVisible();
});
test("fresh on-device planner merges a specific fixture, labels it and excludes a canceled run", async ({
  page,
}) => {
  test.skip(!hasPlanner, "Build local indexes first");
  const [r, next] = middayLX();
  const feed = {
    timestamp: instant,
    now: instant + 0.375,
    version: network.sha256,
    updates: [
      [
        r.id,
        r.date,
        [1, 1, instant + 440, instant - 87, 14, 4, instant + 1370, instant],
      ],
    ],
    notices: [
      {
        kind: "canceled",
        trip: next.id,
        pattern: next.pattern,
        route: "LX",
        serviceDate: next.date,
        time: instant,
      },
    ],
  };
  let calls = 0;
  await page.route("**/api/planning", (route) => {
    calls++;
    return route.fulfill({ json: feed });
  });
  await page.goto("/");
  await expect(button(page, "LX")).toBeVisible();
  expect(calls).toBe(0);
  await destination(page);
  await expect(flightPlan(page)).toContainText("12:07 PM · TripShot arrival");
  await expect(flightPlan(page)).toContainText("12:22 PM · TripShot arrival");
  await expect(page.locator(".trip-changes")).toContainText("Trip canceled");
  expect(calls).toBe(1);
  await expect(flightPlan(page)).toContainText("Scheduled boarding", {
    timeout: 4300,
  });
  await expect(flightPlan(page)).toContainText("12:22 PM · TripShot arrival");
  await expect(page.locator(".trip-changes")).toContainText("Trip canceled");
  expect(calls).toBe(1);
});
test("bad schedule version keeps walking, stops and tracker available", async ({
  page,
}) => {
  test.skip(!hasPlanner, "Build local indexes first");
  await page.route("**/timetable-v1.json", (r) =>
    r.fulfill({ json: { schema: 1, version: "old" } }),
  );
  await page.goto("/");
  await destination(page, "Livingston Student Center");
  await expect(button(page, /Timetable unavailable/)).toBeVisible();
  await expect(button(page, "Show walking route")).toBeVisible();
  await button(page, "Close").tap();
  await expect(button(page, "LX")).toBeVisible();
});
test("compare a selected line at nearby stops without assuming the rider has granted GPS access", async ({
  page,
}) => {
  test.skip(!hasPlanner, "Build local indexes first");
  await page.goto("/");
  await button(page, "LX").tap();
  await button(page, "Expand arrivals").tap();
  await button(page, "Compare departures").tap();
  const choices = page.getByLabel("Departure comparison");
  await expect(choices).toContainText("Livingston Plaza");
  await expect(choices).toContainText("Livingston Student Center");
  await expect(choices).toContainText("min spare");
  await expect(choices).toContainText("Too soon");
  await expect(choices).toContainText("Later");
  await expect(
    choices.locator(".badge").filter({ hasNotText: "LX" }),
  ).toHaveCount(0);
});

test("trip comparison uses a local fix and sends no GPS or destination to the planning endpoint", async ({
  page,
  context,
  browserName,
}) => {
  test.skip(
    !hasPlanner || browserName !== "chromium",
    "Requires Chromium geolocation emulation",
  );
  await context.grantPermissions(["geolocation"]);
  await context.setGeolocation({
    latitude: 40.525106,
    longitude: -74.438584,
    accuracy: 8,
  });
  const requests = [];
  page.on("request", (r) => {
    if (r.url().includes("/api/planning"))
      requests.push([new URL(r.url()).search, r.postData()]);
  });
  await page.goto("/");
  await button(page, "Find my location").tap();
  await button(page, "LX").tap();
  await button(page, "Expand arrivals").tap();
  await button(page, "Can I catch it?").tap();
  await expect(button(page, "From My location")).toBeVisible();
  await expect(page.getByLabel("Departure comparison")).toContainText(
    "min walk",
  );
  await expect.poll(() => requests).toEqual([["", null]]);
  await context.setGeolocation({
    latitude: 40.525106,
    longitude: -74.438584,
    accuracy: 80,
  });
  await expect(page.locator(".journey")).toContainText(
    "more precise location fix",
  );
  await expect(page.locator(".catch-row")).toHaveCount(0);
});
test("multi-line route shows both rides, a timed change and return from preview", async ({
  page,
  browserName,
}) => {
  test.skip(!hasPlanner, "Build local indexes first");
  await page.setViewportSize({ width: 320, height: 640 });
  await page.goto("/");
  await destination(page, "College Hall");
  const transfer = page
    .locator(".ride-card")
    .filter({ hasText: "1 transfer" })
    .first();
  await expect(transfer).toContainText("Change buses here");
  await expect(transfer).toContainText("min connection");
  const stop = await transfer.locator(".trip-leg b").allTextContents();
  const second = await transfer.locator("h2 .badge").last().innerText();
  await transfer.getByText("Show trip on map").tap();
  await expect(page.locator(".trip-map .summary")).toContainText("→");
  await expect(page.locator(".trip-map .summary")).toContainText(
    "Change at " + stop.at(-1),
  );
  if (browserName === "chromium") {
    await expect(page.locator(".trip-change")).toHaveAttribute(
      "aria-label",
      "Change to " + second + " at " + stop.at(-1),
    );
    await expect(page.locator(".trip-change")).toBeInViewport();
    const badge = page.locator(".trip-change span");
    await expect(badge).toBeInViewport({ ratio: 1 });
    const label = await badge.boundingBox();
    const end = await page.locator(".trip-marker").last().boundingBox();
    expect(
      label.x + label.width <= end.x ||
        end.x + end.width <= label.x ||
        label.y + label.height <= end.y ||
        end.y + end.height <= label.y,
    ).toBe(true);
    const credits = await page.locator(".credits").boundingBox();
    const sheet = await page.locator(".compact").boundingBox();
    expect(sheet.y + sheet.height).toBeLessThanOrEqual(credits.y);
  }
  await button(page, "Trip details").tap();
  await expect(page.locator(".trip-change")).toHaveCount(0);
  await expect(transfer).toBeVisible();
});

test("flag missing nearby walks and distinguish separate trips on a single line", async ({
  page,
}) => {
  test.skip(!hasPlanner, "Build local indexes first");
  await page.goto("/");
  await destination(page, "Cook Student Center");
  const choose = async (which, query) => {
    await page.locator(".endpoint").nth(which).tap();
    await page.getByPlaceholder("Stop, building or campus").fill(query);
    await page
      .locator(".journey .row")
      .filter({ hasText: query })
      .first()
      .tap();
  };
  await choose(0, "Douglass Student Center");
  await expect(page.locator(".trip-results")).toContainText(
    "A shorter walk may exist",
  );
  await expect(button(page, "Show walking route")).toHaveCount(0);
  await expect(page.locator(".ride-card").first()).toBeVisible();
  await choose(0, "Scott Hall");
  await choose(1, "Douglass Student Center");
  await expect(page.locator(".trip-results")).not.toContainText(
    "A shorter walk may exist",
  );
  await expect(page.locator(".ride-card").first()).toContainText(
    "Separate F trip",
  );
  await expect(button(page, "Show walking route")).toBeVisible();
});
