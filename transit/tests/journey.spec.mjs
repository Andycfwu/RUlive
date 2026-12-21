import { test, expect } from "@playwright/test";
import { existsSync } from "node:fs";
const hasMap = existsSync("public/walking-v1.json");

test.beforeEach(async ({ page }) => {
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
