import { test, expect } from "@playwright/test";
import { readFileSync, existsSync } from "node:fs";
import network from "../app/gtfs.json" with { type: "json" };
import { Timetable } from "../core/timetable.ts";
const available =
  existsSync("public/timetable-v1.json") &&
  existsSync("public/walking-v1.json");
const key = "rulive-transit-local-v1";
const instant = Date.parse("2026-12-18T17:00:00Z") / 1000;
const saved = (page) =>
  page.evaluate((k) => JSON.parse(localStorage.getItem(k)), key);
const button = (p, name) =>
  p.getByRole("button", { name, exact: typeof name === "string" });
const tap = (p, name) => button(p, name).first().tap();
async function open(p, tab) {
  await tap(p, "Search stops and routes");
  await tap(p, "Saved trips and classes");
  if (tab) await tap(p, tab);
}
test.beforeEach(async ({ page }) => {
  test.skip(!available, "Requires private planner inputs");
  await page.addInitScript(() => localStorage.setItem("auto-location", "off"));
  await page.clock.setFixedTime(new Date(instant * 1000));
  await page.route("**/api/**", (r) => r.fulfill({ status: 503 }));
});
test("save a stop, route, building and commute, reopen them after reload and reverse in the afternoon", async ({
  page,
}) => {
  await page.goto("/");
  await tap(page, "Search stops and routes");
  await tap(page, "Save Livingston Plaza stop");
  const query = page.getByPlaceholder("Search by name or campus");
  await query.fill("LX");
  await tap(page, "Save LX route");
  await query.fill("Scott Hall");
  await tap(page, "Save Scott Hall building");
  await page
    .locator(".savable .row")
    .filter({ hasText: "Scott Hall" })
    .first()
    .tap();
  await tap(page, "Save trip");
  await expect(button(page, "Trip saved")).toHaveAttribute(
    "aria-pressed",
    "true",
  );
  await page.reload();
  await open(page);
  await expect(page.locator(".advice")).toContainText("Return trip");
  await expect(page.locator(".advice")).toContainText(
    "Scott Hall → Livingston Plaza",
  );
  const current = await saved(page);
  expect(current.stars).toHaveLength(3);
  expect(current.trips[0].from).toBe("s:10071");
  expect(Object.keys(current.trips[0])).toEqual(["from", "to"]);
  await tap(page, "Unsave Livingston Plaza");
  await tap(page, "Unsave Scott Hall");
  await tap(page, "Unsave trip to Scott Hall");
  await page.locator(".savable .row").filter({ hasText: "LX" }).tap();
  await expect(button(page, "LX")).toHaveAttribute("aria-pressed", "true");
  expect((await saved(page)).stars).toEqual(["r:LX"]);
  expect((await saved(page)).trips).toHaveLength(0);
});
test("enter, edit and remove a class, export one local departure and open arrive-by directions", async ({
  page,
  browserName,
}) => {
  await page.setViewportSize({ width: 320, height: 640 });
  await page.goto("/");
  await tap(page, "Search stops and routes");
  await page.getByPlaceholder("Search by name or campus").fill("Scott Hall");
  await page
    .locator(".savable .row")
    .filter({ hasText: "Scott Hall" })
    .first()
    .tap();
  await tap(page, "Add class");
  await page.getByPlaceholder("e.g. Linear Algebra").fill("Data Structures");
  await page.getByLabel("Class starts · Eastern").fill("13:00");
  await tap(page, "Mon");
  await tap(page, "Save class");
  await expect(page.locator(".advice")).toContainText("Data Structures");
  await expect(page.locator(".advice")).toContainText("LX · Leave");
  await expect(page.locator(".lesson")).toContainText("Mon Fri");
  expect(
    await page
      .locator(".sheet")
      .evaluate((e) => e.scrollWidth <= e.clientWidth),
  ).toBe(true);
  if (browserName === "chromium") {
    const download = page.waitForEvent("download");
    await tap(page, "Export leave reminder (.ics)");
    const file = await download;
    const text = readFileSync(await file.path(), "utf8");
    expect(text).toContain("SUMMARY:Leave for Data Structures");
    expect(text).toContain("BEGIN:VALARM");
    expect(text).not.toContain("10071");
    await file.delete();
  }
  await page.locator(".lesson .row").tap();
  await page.getByPlaceholder("e.g. Linear Algebra").fill("CS 112");
  await tap(page, "Save class");
  await expect(page.locator(".lesson")).toContainText("CS 112");
  await tap(page, "Directions");
  await expect(button(page, "Arrive by")).toHaveAttribute(
    "aria-pressed",
    "true",
  );
  await expect(page.getByLabel("Trip time in New Jersey")).toHaveValue("12:55");
  await tap(page, "Close");
  await open(page, "Classes");
  await tap(page, "Remove class");
  await tap(page, "Confirm removal");
  expect((await saved(page)).classes).toHaveLength(0);
});
test("preview and confirm one iCalendar event without uploading the file", async ({
  page,
}) => {
  const requests = [];
  page.on("request", (r) => {
    if (r.url().includes("/api/"))
      requests.push(r.method() + " " + r.url() + " " + r.postData());
  });
  await page.goto("/");
  await open(page, "Classes");
  const text = [
    "BEGIN:VCALENDAR",
    "VERSION:2.0",
    "BEGIN:VEVENT",
    "UID:class",
    "SUMMARY:Econometrics",
    "LOCATION:Scott Hall 123",
    "DESCRIPTION:SENSITIVE_VALUE",
    "DTSTART;TZID=America/New_York:20261218T144000",
    "RRULE:FREQ=WEEKLY;BYDAY=FR;COUNT=4",
    "EXDATE;TZID=America/New_York:20261225T144000",
    "END:VEVENT",
    "END:VCALENDAR",
  ].join("\r\n");
  await page.locator('input[type="file"]').setInputFiles({
    name: "my-data.ics",
    mimeType: "text/calendar",
    buffer: Buffer.from(text),
  });
  await expect(page.getByText("1 for review · 0 unsupported")).toBeVisible();
  expect(await saved(page)).toBeNull();
  await tap(page, /Econometrics/);
  await expect(button(page, /Destination Scott Hall/)).toBeVisible();
  await tap(page, "Save class");
  await expect(page.locator(".lesson")).toContainText("Econometrics");
  const data = await saved(page);
  expect(data.classes[0].skip).toHaveLength(1);
  expect(JSON.stringify(data)).not.toMatch(
    /SENSITIVE_VALUE|Scott Hall 123|VCALENDAR/,
  );
  expect(requests.join(" ")).not.toMatch(
    /POST|Econometrics|Scott|SENSITIVE_VALUE|my-data/,
  );
});
test("opt-in foreground leave reminder uses a mapped walk with a five-minute early goal", async ({
  page,
}) => {
  await page.goto("/");
  await tap(page, "Search stops and routes");
  await tap(page, "Plan a trip");
  await page
    .getByPlaceholder("Stop, building or campus")
    .fill("Livingston Student Center");
  await page.locator(".journey .row").first().tap();
  await tap(page, "Add class");
  await page.getByPlaceholder("e.g. Linear Algebra").fill("Workshop");
  await page.getByLabel("Class starts · Eastern").fill("12:08");
  await page.getByLabel(/Remind me when/).check();
  await tap(page, "Save class");
  await expect(page.locator(".lesson")).toContainText("Reminder on");
  await tap(page, "Close");
  await expect(page.locator(".alert-banner")).toContainText(
    "Leave now for Workshop",
  );
  await expect(page.locator(".alert-banner")).toContainText("Walking estimate");
  await tap(page, "Dismiss reminder");
  await expect(page.locator(".alert-banner")).toHaveCount(0);
});
test("service disruptions appear only for subscribed stops or lines and stay off the compact launch by default", async ({
  page,
}) => {
  const t = new Timetable(
    JSON.parse(readFileSync("public/timetable-v1.json")),
    network.sha256,
    network.network,
    network.stops,
  );
  const runs = t.service(instant, instant + 3600, instant).runs;
  const notices = ["B", "LX"].map((id) => {
    const r = runs.find((r) => r.route === id && r.calls[0].board > instant);
    return {
      kind: "canceled",
      route: id,
      pattern: r.pattern,
      trip: r.id,
      time: id === "LX" ? instant - 85 : instant,
      serviceDate: r.date,
    };
  });
  let requests = 0;
  await page.route("**/api/planning", (r) => {
    requests++;
    return r.fulfill({
      json: {
        timestamp: instant,
        now: instant + 0.25,
        version: network.sha256,
        updates: [],
        notices,
      },
    });
  });
  await page.goto("/");
  await expect(button(page, "LX")).toBeVisible();
  expect(requests).toBe(0);
  await tap(page, "Search stops and routes");
  const q = page.getByPlaceholder("Search by name or campus");
  await q.fill("LX");
  await tap(page, "Save LX route");
  await q.fill("");
  await tap(page, "Saved trips and classes");
  await tap(page, "Alerts");
  await expect(page.locator(".trip-changes")).toContainText("Trip canceled");
  await page.getByLabel(/Alert me about/).check();
  await tap(page, "Close");
  await expect(page.locator(".alert-banner")).toContainText("LX ·");
  await expect(page.locator(".alert-banner")).not.toContainText("B ·");
  expect(requests).toBe(1);
  // A new feed header cannot extend the older LX cancellation. B remains
  // fresh but the rider has not subscribed to it.
  await expect(page.locator(".alert-banner")).toHaveCount(0, { timeout: 6000 });
  expect(requests).toBe(1);
});
test("unavailable storage leaves the tracker and temporary favorites usable", async ({
  page,
}) => {
  await page.addInitScript(() => {
    Object.defineProperty(window, "localStorage", {
      get() {
        throw Error("blocked");
      },
    });
  });
  await page.goto("/");
  await tap(page, "Search stops and routes");
  await tap(page, "Save Livingston Plaza stop");
  await tap(page, "Saved trips and classes");
  await expect(page.locator(".saved-panel")).toContainText(
    "Storage is unavailable",
  );
  await expect(button(page, "Unsave Livingston Plaza")).toBeVisible();
  await tap(page, "Close");
  await expect(button(page, "LX")).toBeVisible();
});

test("distinguish nearby footprints and restore the exact outdoor point", async ({
  page,
}) => {
  await page.setViewportSize({ width: 320, height: 640 });
  await page.goto("/");
  await tap(page, "Search stops and routes");
  await page.getByPlaceholder("Search by name or campus").fill("4152");
  const points = page
    .locator(".savable .row")
    .filter({ hasText: "Lynton Residence Hall" });
  await expect(points).toHaveCount(2);
  await expect(points.filter({ hasText: "West point" })).toHaveCount(1);
  await points.filter({ hasText: "East point" }).tap();
  await expect(page.getByLabel("Walking directions")).toContainText(
    "Finish on an alternate path",
  );
  await tap(page, "Save trip");
  await expect(button(page, "Trip saved")).toHaveAttribute(
    "aria-pressed",
    "true",
  );
  expect((await saved(page)).trips[0].to).toBe("b:251382006");
  await page.reload();
  await open(page);
  await page
    .locator(".savable .row")
    .filter({ hasText: "East point" })
    .first()
    .tap();
  const endpoint = button(page, /To Lynton.*East point/);
  await expect(endpoint).toBeVisible();
  expect(
    await endpoint
      .locator("span")
      .evaluate((e) => e.scrollWidth <= e.clientWidth),
  ).toBe(true);
  expect(
    await page
      .locator(".sheet")
      .evaluate((e) => e.scrollWidth <= e.clientWidth),
  ).toBe(true);
});
