import { test, expect } from "@playwright/test";
import network from "../app/gtfs.json" with { type: "json" };
test.beforeEach(async ({ page }) => {
  await page.route("**/api/events*", (r) => r.fulfill({ status: 503 }));
  await page.route("**/api/arrivals", (r) =>
    r.fulfill({
      json: {
        timestamp: 1000,
        now: 1001,
        arrivals: [1210, 1580, 2010].map((at, i) => ({
          route: "LX",
          pattern: 0,
          trip: "t" + i,
          stop: "10071",
          at,
          time: 1000,
          id: String(i),
          label: "test" + i,
        })),
      },
    }),
  );
  await page.route("**/api/vehicles", (route) =>
    route.fulfill({
      json: {
        timestamp: 1000,
        now: 1001,
        buses: ["LX", "LX", "B"].map((name, i) => ({
          id: String(i),
          route: name,
          pattern: 0,
          label: "test" + i,
          time: 1000,
          point: [-74.452, 40.51 + 0.006 * i],
        })),
      },
    }),
  );
  await page.clock.setFixedTime(new Date("2026-12-18T17:00:00Z"));
});
test("route-first mobile flow", async ({ page }) => {
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  const button = (name) => page.getByRole("button", { name, exact: true });
  await page.goto("/");
  await expect(button("REXB")).toHaveCount(0);
  await expect(page.locator(".compact")).not.toContainText("min");
  await expect(page.locator(".compact .stop")).toHaveCount(0);
  await expect(page.locator(".logo")).toHaveCount(0);
  await button("LX").tap();
  await expect(button("LX")).toHaveAttribute("aria-pressed", "true");
  await expect(page.locator(".summary")).toContainText("Livingston Plaza");
  await expect(page.locator(".summary")).toContainText("Toward College Ave");
  await expect(page.locator(".eta")).toHaveText("3 min");
  await button("View all arrivals").tap();
  await expect(page.locator(".row")).toHaveCount(3);
  await page.locator(".row").first().tap();
  await expect(page.getByText(/LX · Bus test0/)).toBeVisible();
  await button("Close").tap();
  await button("LX").tap();
  await expect(page.locator(".summary")).toHaveCount(0);
  await button("Expand arrivals").tap();
  await button("Pin stop").tap();
  await button("BL").tap();
  await expect(page.getByText(/skips this stop/)).toBeVisible();
  await button("Pinned").tap();

  await expect(page.locator(".stop strong")).toHaveText("Jersey Mike's Arena");
  await page.locator(".chips button").last().tap();
  await page.getByPlaceholder("Search routes").fill("rexb");
  await page.locator(".row").first().tap();
  await expect(button("REXB")).toHaveAttribute("aria-pressed", "true");
  await button("Appearance").tap();
  await button("Dark").tap();
  await expect(page.locator("main")).toHaveAttribute("data-dark", "true");
  await page.locator(".area").tap();
  await page.locator(".row").filter({ hasText: "Busch" }).tap();
  await expect(button("REXB")).toBeVisible();
  await button("Search stops and routes").tap();
  await page.getByPlaceholder("Search by name or campus").fill("yard");
  await page.locator(".row").first().tap();
  await button("Expand arrivals").tap();
  await expect(page.locator(".stop strong")).toHaveText("The Yard");
  await expect
    .poll(() =>
      page.locator(".sheet").evaluate((e) => e.scrollWidth <= e.clientWidth),
    )
    .toBe(true);
  expect(errors).toEqual([]);
});
test("map markers filter and swipe opens and closes arrivals", async ({
  page,
  browserName,
}) => {
  test.skip(browserName !== "chromium", "Native touch input via CDP");
  await page.goto("/");
  await expect(page.locator(".bus")).toHaveCount(3);
  const plaza = await page.locator(".station.chosen").elementHandle();
  await page.locator(".chips button").first().tap();
  await expect(page.locator(".bus")).toHaveCount(2);
  await expect(page.locator(".bus")).toHaveText(["LX", "LX"]);
  expect(
    await plaza.evaluate(
      (el) => el === document.querySelector(".station.chosen"),
    ),
  ).toBe(true);
  await expect(page.locator(".station.chosen")).toHaveText("Livingston Plaza");
  await expect(page.locator(".station")).toHaveCount(6);
  const client = await page.context().newCDPSession(page);
  for (const direction of [-1, 1]) {
    const box = await page.locator(".handle").boundingBox();
    for (const [type, dy] of [
      ["touchStart", 0],
      ["touchMove", 60],
      ["touchMove", 140],
      ["touchEnd", 140],
    ]) {
      await client.send("Input.dispatchTouchEvent", {
        type,
        touchPoints:
          type === "touchEnd"
            ? []
            : [{ x: 180, y: box.y + 10 + direction * dy }],
      });
    }
    await expect(
      page.locator(direction === -1 ? ".expanded" : ".compact"),
    ).toBeVisible();
  }
});
test("location changes and pinned stop", async ({
  page,
  context,
  browserName,
}) => {
  test.skip(browserName !== "chromium", "Chromium permission simulation");
  await context.grantPermissions(["geolocation"]);
  await context.setGeolocation({ latitude: 40.52375, longitude: -74.458 });
  await page.goto("/");
  await expect(page.locator(".area")).toHaveText("Busch");
  await page.getByLabel("Expand arrivals").tap();
  await page.getByText("Pin stop", { exact: true }).tap();
  await context.setGeolocation({ latitude: 40.52505, longitude: -74.43857 });
  await expect(page.locator(".stop strong")).toHaveText("Busch Student Center");
  await page.getByText("Pinned", { exact: true }).tap();
  await expect(page.locator(".area")).toHaveText("Livingston");
});
test("compact sheet fits every campus on narrow screens", async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 640 });
  await page.goto("/");
  for (const name of [
    "Busch",
    "College Ave",
    "Cook",
    "Douglass",
    "Livingston",
  ]) {
    await page.locator(".area").tap();
    await page.locator(".row").filter({ hasText: name }).tap();
    expect(
      await page
        .locator(".sheet")
        .evaluate(
          (e) =>
            e.scrollWidth <= e.clientWidth && e.scrollHeight <= e.clientHeight,
        ),
    ).toBe(true);
  }
});

test("weekend shortcuts and off-day routes remain searchable", async ({
  page,
}) => {
  await page.clock.setFixedTime(new Date("2026-12-19T17:00:00Z"));
  await page.goto("/");
  await expect(page.locator(".chips button")).toHaveText([
    "WKND1",
    "WKND2",
    /More/,
  ]);
  await page.locator(".chips button").last().tap();
  await page.getByPlaceholder("Search routes").fill("lx");
  await page.locator(".row").filter({ hasText: "LX" }).first().tap();
  await expect(page.locator(".destination")).toContainText("Livingston Plaza");
});
test("shuttle-only stops surface their route and persist by ID", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByLabel("Search stops and routes").tap();
  await page.getByPlaceholder("Search by name or campus").fill("HELIX H-1");
  await page.locator(".row").first().tap();
  await expect(page.locator(".chips button")).toHaveText(["HLX", /More/]);
  await page.getByLabel("Expand arrivals").tap();
  await page.getByText("Pin stop", { exact: true }).tap();
  await page.reload();
  await expect(page.locator(".chips button")).toHaveText(["HLX", /More/]);
  await page.getByRole("button", { name: "HLX", exact: true }).tap();
  await expect(page.locator(".destination")).toContainText("HELIX H-1");
});
test("map marker shows the prediction for the same vehicle", async ({
  page,
  browserName,
}) => {
  test.skip(browserName !== "chromium", "Requires WebGL");
  await page.goto("/");
  await expect(page.locator(".feed-status")).toHaveText("LIVE");
  await page.getByLabel("LX bus test0").tap();
  await expect(page.locator(".bus-strip")).toContainText("#test0");
  await expect(page.locator(".sheet .row")).toHaveCount(0);
  await page.getByLabel("Show bus details").tap();
  await expect(page.locator(".sheet h1")).toContainText("LX · Bus test0");
  await expect(page.locator(".sheet")).toContainText("TripShot position");
  await expect(page.locator(".sheet")).toContainText(
    "Livingston Plaza · 3 min",
  );
});
test("feed failure clears vehicles while routes remain usable", async ({
  page,
}) => {
  await page.route("**/api/vehicles", (route) =>
    route.fulfill({ status: 503, json: {} }),
  );
  await page.goto("/");
  await expect(page.locator(".feed-status")).toHaveText("OFF");
  await expect(page.locator(".bus")).toHaveCount(0);
  await page.getByRole("button", { name: "LX", exact: true }).tap();
  await expect(page.locator(".eta")).toHaveText("3 min");
});
test("a displayed position expires without a replacement", async ({
  page,
  browserName,
}) => {
  test.skip(browserName !== "chromium", "Requires WebGL");
  await page.route("**/api/vehicles", (route) =>
    route.fulfill({
      json: {
        timestamp: 1000,
        now: 1000,
        buses: [
          {
            id: "1",
            label: "test",
            time: 913,
            route: "LX",
            pattern: 0,
            point: [-74.452, 40.51],
          },
        ],
      },
    }),
  );
  await page.goto("/");
  await expect(page.locator(".bus")).toHaveCount(1);
  await expect(page.locator(".feed-status")).toHaveText("NO GPS", {
    timeout: 5500,
  });
  await expect(page.locator(".bus")).toHaveCount(0);
});

test("prediction outage leaves GPS working and never implies a skipped stop", async ({
  page,
}) => {
  await page.route("**/api/arrivals", (r) =>
    r.fulfill({ status: 503, json: {} }),
  );
  await page.goto("/");
  await page.getByRole("button", { name: "LX", exact: true }).tap();
  await expect(page.locator(".feed-status")).toHaveText("LIVE");
  await expect(page.locator(".summary")).toContainText("Arrivals unavailable");
  await expect(page.locator(".eta")).toHaveText("—");
  await page.getByLabel("View all arrivals").tap();
  await expect(page.locator(".sheet")).toContainText("Arrivals unavailable");
  await expect(page.locator(".row")).toHaveCount(0);
});
test("due predictions disappear without waiting for a new feed", async ({
  page,
}) => {
  await page.route("**/api/arrivals", (r) =>
    r.fulfill({
      json: {
        timestamp: 1000,
        now: 1000,
        arrivals: [
          {
            route: "LX",
            pattern: 0,
            trip: "a",
            stop: "10071",
            at: 1004,
            time: 1000,
            id: "0",
            label: "test0",
          },
        ],
      },
    }),
  );
  await page.goto("/");
  await page.getByRole("button", { name: "LX", exact: true }).tap();
  await expect(page.locator(".eta")).toHaveText("Due");
  await expect(page.locator(".summary")).toContainText(
    "No upcoming predictions",
    { timeout: 6500 },
  );
  await expect(page.locator(".eta")).toHaveText("—");
});

test("smooth LX updates survive isolation and respect reduced motion", async ({
  page,
  browserName,
}) => {
  test.skip(browserName !== "chromium", "Requires WebGL");
  test.setTimeout(35000);
  let time = 1000;
  await page.route("**/api/vehicles", (r) => {
    const reportTime = time;
    return r.fulfill({
      json: {
        timestamp: reportTime,
        now: reportTime,
        buses: [
          {
            route: "LX",
            pattern: 0,
            id: "x",
            label: "test",
            time: reportTime,
            point:
              reportTime === 1000
                ? [-74.4517, 40.51945]
                : [-74.45396, 40.51754],
          },
        ],
      },
    });
  });
  await page.goto("/");
  const marker = page.getByLabel("LX bus test");
  await expect(marker).toBeVisible();
  time = 1015;
  const next = page.waitForResponse((r) => r.url().endsWith("/api/vehicles"), {
    timeout: 20000,
  });
  await next;
  await page.getByRole("button", { name: "LX", exact: true }).tap();
  const samples = async () =>
    marker.evaluate(async (el) => {
      const points = [];
      for (let i = 0; i < 10; i++) {
        await new Promise((done) => setTimeout(done, 75));
        points.push(el.getBoundingClientRect().x);
      }
      return points;
    });
  const xs = await samples();
  expect(new Set(xs).size).toBeGreaterThan(4);
  expect(xs.at(-1)).toBeLessThan(xs[0]);
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.waitForTimeout(200);
  const rest = await samples();
  expect(rest[0]).toBeLessThan(xs.at(-1));
  expect(new Set(rest).size).toBe(1);
});
test("automatic location prioritizes served routes, shows nearby stops and respects manual selection", async ({
  page,
  context,
  browserName,
}) => {
  test.skip(browserName !== "chromium", "Chromium permission simulation");
  await context.grantPermissions(["geolocation"]);
  await context.setGeolocation({
    latitude: 40.525106,
    longitude: -74.438584,
    accuracy: 8,
  });
  await page.goto("/");
  await expect(page.getByLabel("Find my location")).toHaveAttribute(
    "aria-pressed",
    "true",
  );
  await expect(page.locator(".chips button")).toHaveText([
    "LX",
    "B",
    "REXL",
    "BL",
    /More/,
  ]);
  await page.getByLabel("Expand arrivals").tap();
  await expect(page.locator(".stop strong")).toHaveText("Livingston Plaza");
  await expect(page.getByText("Nearby stops · straight line")).toBeVisible();
  await expect(
    page.locator(".row").filter({ hasText: "Jersey Mike" }),
  ).toContainText("190 m");
  await page.getByRole("button", { name: "BL", exact: true }).tap();
  await expect(page.locator(".stop strong")).toHaveText("Jersey Mike's Arena");
  await page.getByLabel("Search stops and routes").tap();
  await expect(page.locator(".row").first()).toContainText("Livingston Plaza");
  await expect(page.locator(".row").first()).toContainText("LX · B · REXL");
  await page.locator(".row").filter({ hasText: "Quads" }).tap();
  await context.setGeolocation({ latitude: 40.49957, longitude: -74.44824 });
  await expect(page.getByLabel("Find my location")).toHaveAttribute(
    "aria-pressed",
    "false",
  );
  await expect(page.locator(".area")).toHaveText("Livingston");
  await page.getByLabel("Find my location").tap();
  await expect(page.locator(".area")).toHaveText("College Ave");
  await expect(page.locator(".chips")).not.toContainText("BL");
  await page.getByLabel("Find my location").tap();
  await page.reload();
  await expect(page.getByLabel("Find my location")).toHaveAttribute(
    "aria-pressed",
    "false",
  );
});
test("weak GPS and off-campus fixes keep manual controls usable", async ({
  page,
  context,
  browserName,
}) => {
  test.skip(browserName !== "chromium", "Chromium permission simulation");
  await context.grantPermissions(["geolocation"]);
  await context.setGeolocation({
    latitude: 40.5238,
    longitude: -74.4582,
    accuracy: 850,
  });
  await page.goto("/");
  await expect(page.locator(".notice")).toContainText("approximate");
  await expect(page.locator(".area")).toHaveText("Livingston");
  await context.setGeolocation({ latitude: 40.7, longitude: -74.45 });
  await expect(page.locator(".notice")).toContainText("Outside");
  await page.locator(".area").tap();
  await page.locator(".row").filter({ hasText: "Cook" }).tap();
  await expect(page.locator(".area")).toHaveText("Cook");
});

test("blocked location keeps routes available without a false GPS dot", async ({
  page,
  browserName,
}) => {
  test.skip(browserName !== "chromium", "Chromium permission simulation");
  await page.context().grantPermissions([]);
  await page.goto("/");
  await expect(page.locator(".notice")).toContainText("Location blocked");
  await expect(page.locator(".gps")).toHaveCount(0);
  await page.getByRole("button", { name: "LX", exact: true }).tap();
  await expect(page.locator(".destination")).toContainText("Livingston Plaza");
});
test("a visible ETA changes at the minute boundary between polls", async ({
  page,
}) => {
  let reads = 0;
  await page.route("**/api/arrivals", (r) => {
    reads++;
    return r.fulfill({
      json: {
        timestamp: 1000,
        now: 1000,
        arrivals: [
          {
            route: "LX",
            pattern: 0,
            trip: "edge",
            stop: "10071",
            at: 1064,
            time: 1000,
            id: "0",
            label: "test0",
          },
        ],
      },
    });
  });
  await page.goto("/");
  await page.getByRole("button", { name: "LX", exact: true }).tap();
  await expect(page.locator(".eta")).toHaveText("1 min");
  const initial = reads;
  await expect(page.locator(".eta")).toHaveText("Due", { timeout: 6000 });
  expect(reads).toBe(initial);
});

test("break service uses the existing compact tray and isolates a winter loop", async ({
  page,
}) => {
  test.skip(
    !network.network.some((r) => r.id === "Winter 1"),
    "Archive predates break service",
  );
  await page.clock.setFixedTime(new Date("2026-12-23T17:00:00Z"));
  await page.route("**/api/arrivals", (r) =>
    r.fulfill({
      json: {
        timestamp: 1000,
        now: 1001,
        arrivals: [
          {
            route: "Winter 1",
            pattern: 0,
            trip: "winter",
            stop: "10071",
            at: 1210,
            time: 1000,
            id: "w",
            label: "test",
          },
        ],
      },
    }),
  );
  const button = (name) => page.getByRole("button", { name, exact: true });
  await page.goto("/");
  await expect(button("Winter 2")).toBeVisible();
  await expect(button("WKND1")).toHaveCount(0);
  await button("Winter 1").tap();
  await expect(button("Winter 1")).toHaveAttribute("aria-pressed", "true");
  await expect(page.locator(".summary")).toContainText("Livingston Plaza");
  await expect(page.locator(".eta")).toHaveText("3 min");
});
