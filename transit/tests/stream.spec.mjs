import { test, expect } from "@playwright/test";
import network from "../app/gtfs.json" with { type: "json" };

function predictions(minutes, time = 1000) {
  return {
    timestamp: time,
    now: time,
    arrivals: [
      {
        route: "LX",
        pattern: 0,
        stop: "10071",
        trip: "t",
        at: time + minutes * 60 + 25,
        time,
        id: "fixture",
        label: "fixture",
      },
    ],
  };
}
const gps = { timestamp: 1000, now: 1000, buses: [] };
const snapshot = {
  version: network.sha256,
  buses: gps,
  arrivals: predictions(3),
};
async function setup(page, isolate = "LX", day = "2026-12-18") {
  const calls = [];
  await page.route("**/api/vehicles", (r) => {
    calls.push("gps");
    return r.fulfill({ json: gps });
  });
  await page.route("**/api/arrivals", (r) => {
    calls.push("eta");
    return r.fulfill({ json: predictions(6, 1002) });
  });
  await page.addInitScript(() => {
    window.sources = [];
    window.EventSource = class extends EventTarget {
      constructor(url) {
        super();
        this.url = url;
        window.sources.push(this);
      }
      close() {
        this.closed = true;
      }
    };
  });
  await page.clock.setFixedTime(new Date(day + "T17:00:00Z"));
  await page.goto("/");
  if (isolate)
    await page.getByRole("button", { name: isolate, exact: true }).tap();
  await page.waitForFunction(() => window.sources.length > 0);
  return calls;
}
function emit(page, event, data) {
  return page.evaluate(
    ([type, payload]) =>
      window.sources
        .at(-1)
        .dispatchEvent(
          new MessageEvent(type, { data: JSON.stringify(payload) }),
        ),
    [event, data],
  );
}
test("one stream serves both feeds and a missing feed polls independently", async ({
  page,
}) => {
  const calls = await setup(page);
  await emit(page, "snapshot", snapshot);
  await expect(page.locator(".eta")).toHaveText("3 min");
  await expect(page.locator(".feed-status")).toHaveText("NO GPS");
  await emit(page, "arrivals", predictions(4, 1001));
  await expect(page.locator(".eta")).toHaveText("4 min");
  expect(calls).toEqual([]);
  await emit(page, "arrivals", null);
  await expect(page.locator(".eta")).toHaveText("6 min");
  expect(calls).toEqual(["eta"]);
  await emit(page, "arrivals", predictions(1, 1001));
  await expect(page.locator(".eta")).toHaveText("6 min");
  await emit(page, "arrivals", predictions(2, 1003));
  await expect(page.locator(".eta")).toHaveText("2 min");
  expect(await page.evaluate(() => window.sources.map((s) => s.url))).toEqual([
    "/api/events?stop=10071",
  ]);
});
test("schedule mismatch falls back and a foreground reconnect replaces polling", async ({
  page,
}) => {
  const calls = await setup(page);
  await emit(page, "snapshot", { ...snapshot, version: "other" });
  await expect(page.locator(".eta")).toHaveText("6 min");
  await expect.poll(() => calls.length).toBe(2);
  await page.evaluate(() => {
    Object.defineProperty(document, "hidden", {
      value: true,
      configurable: true,
    });
    document.dispatchEvent(new Event("visibilitychange"));
  });
  expect(await page.evaluate(() => window.sources[0].closed)).toBe(true);
  await page.evaluate(() => {
    delete document.hidden;
    document.dispatchEvent(new Event("visibilitychange"));
  });
  await emit(page, "snapshot", snapshot);
  await expect(page.locator(".eta")).toHaveText("3 min");
  expect(calls.length).toBe(2);
});
test("a stalled connection starts fallback without waiting for the browser to time out", async ({
  page,
}) => {
  const calls = await setup(page);
  await expect(page.locator(".eta")).toHaveText("6 min", { timeout: 6500 });
  await expect.poll(() => calls.length).toBe(2);
  expect(await page.evaluate(() => window.sources[0].closed)).toBe(true);
});
test("arrival patches refresh the board and a missing base triggers recovery", async ({
  page,
}) => {
  const calls = await setup(page);
  await emit(page, "snapshot", snapshot);
  await emit(page, "patch", {
    base: 1000,
    now: 1010,
    timestamp: 1010,
    rows: [[0, 1155, 1010]],
  });
  await expect(page.locator(".eta")).toHaveText("2 min");
  await emit(page, "patch", {
    base: 1015,
    now: 1016,
    timestamp: 1016,
    rows: [],
  });
  await expect.poll(() => calls.length).toBe(2);
  expect(await page.evaluate(() => window.sources[0].closed)).toBe(true);
});

test("a consistent LX stream advances past the fix without polling and reduced motion returns to GPS", async ({
  page,
}) => {
  const calls = await setup(page);
  const report = (time, point) => ({
    now: time,
    timestamp: time,
    buses: [{ id: "lx", label: "probe", pattern: 0, route: "LX", time, point }],
  });
  await emit(page, "snapshot", {
    ...snapshot,
    buses: report(1000, [-74.43271, 40.52147]),
  });
  const marker = page.getByLabel("LX bus probe");
  await expect(marker).toBeVisible();
  await emit(page, "buses", report(1015, [-74.43337, 40.51999]));
  await page.waitForTimeout(3300);
  await emit(page, "buses", report(1030, [-74.43489, 40.5193]));
  await page.waitForTimeout(3300);
  const x = () => marker.evaluate((el) => el.getBoundingClientRect().x);
  const fix = await x();
  await expect.poll(x, { timeout: 6500 }).toBeLessThan(fix - 1);
  await page.emulateMedia({ reducedMotion: "reduce" });
  await expect.poll(x).toBeGreaterThan(fix - 0.5);
  expect(calls).toEqual([]);
});

test("LX close-up follows a fresh fix, survives theme changes and yields to gestures", async ({
  page,
}) => {
  const calls = await setup(page);
  const report = (time, point) => ({
    timestamp: time,
    now: time,
    buses: [
      { time, point, route: "LX", pattern: 0, id: "fixture", label: "example" },
    ],
  });
  await emit(page, "snapshot", {
    ...snapshot,
    buses: report(1000, [-74.4394, 40.52433]),
  });
  const pin = page.getByLabel("LX bus example");
  await expect(pin).toBeVisible();
  await expect(pin).not.toHaveAttribute("data-bus-model");
  await pin.tap();
  await expect(pin).toHaveAttribute("data-bus-model", "LX");
  await expect(page.locator(".bus-strip")).toContainText("#example");
  await expect(page.getByLabel("Point map north")).toBeVisible();
  await expect(page.locator("header")).toBeHidden();
  await expect(pin).toHaveCSS("opacity", "0");
  await page.emulateMedia({ colorScheme: "dark" });
  await expect(page.locator("main")).toHaveAttribute("data-dark", "true");
  await expect(pin).toHaveAttribute("data-bus-model", "LX");
  const center = () => pin.evaluate((el) => el.getBoundingClientRect().left);
  const original = await center();
  await emit(page, "buses", report(1015, [-74.43899, 40.52476]));
  await page.waitForTimeout(1750);
  await expect(pin).toHaveAttribute("data-bus-model", "LX");
  expect(Math.abs((await center()) - original)).toBeLessThan(4);
  await page.mouse.move(74, 202);
  await page.mouse.down();
  await page.mouse.move(154, 202, { steps: 10 });
  // End with a hold so this tests a deliberate pan. A flick can carry the
  // model beyond the culling margin before the next report.
  await page.waitForTimeout(220);
  await page.mouse.up();
  await page.waitForTimeout(600);
  await expect(pin).toHaveAttribute("data-bus-model", "LX");
  const panned = await center();
  expect(panned).toBeGreaterThan(original + 35);
  await emit(page, "buses", report(1030, [-74.43874, 40.52502]));
  await expect.poll(center).toBeGreaterThan(panned + 25);
  await page.getByLabel("Follow bus").tap();
  await expect
    .poll(async () => Math.abs((await center()) - original))
    .toBeLessThan(3);
  await expect(page.getByLabel("Follow bus")).toHaveCount(0);
  await emit(page, "buses", report(1045, [-74.45, 40.54]));
  await expect(pin).not.toHaveAttribute("data-bus-model");
  await emit(page, "buses", { timestamp: 1060, now: 1060, buses: [] });
  await expect(pin).toHaveCount(0);
  await expect(page.locator(".bus-strip")).toContainText("GPS unavailable");
  await page.getByLabel("Exit bus view").tap();
  await expect(
    page.getByRole("button", { name: "LX", exact: true }),
  ).toHaveAttribute("aria-pressed", "true");
  expect(calls).toEqual([]);
});

test("a blocked 3D chunk leaves LX pins, details and arrivals available", async ({
  page,
}) => {
  const calls = await setup(page);
  await emit(page, "snapshot", {
    ...snapshot,
    buses: {
      ...gps,
      buses: [
        {
          time: 1000,
          route: "LX",
          id: "fixture",
          label: "fallback",
          point: [-74.43899, 40.52476],
          pattern: 0,
        },
      ],
    },
  });
  const pin = page.getByLabel("LX bus fallback");
  await expect(pin).toBeVisible();
  const errors = [];
  page.on("pageerror", (err) => errors.push(err.message));
  let blocked = 0;
  await page.route("**/_next/static/chunks/*.js*", (r) => {
    blocked++;
    return r.abort();
  });
  await pin.tap();
  await expect.poll(() => blocked).toBeGreaterThan(0);
  await expect(pin).not.toHaveAttribute("data-bus-model");
  await expect(pin).toHaveCSS("opacity", "1");
  await page.getByLabel("Show bus details").tap();
  await expect(page.locator(".sheet")).toContainText(
    "Livingston Plaza · 3 min",
  );
  await page.getByLabel("Collapse panel").tap();
  await page.getByLabel("Exit bus view").tap();
  await expect(page.locator(".eta")).toHaveText("3 min");
  expect(errors).toEqual([]);
  expect(calls).toEqual([]);
});

test("LX simulation runs independently of live data", async ({ page }) => {
  const requests = [];
  page.on("request", (request) => {
    if (new URL(request.url()).pathname.startsWith("/api/"))
      requests.push(request.url());
  });
  await page.goto("/lx-test", { waitUntil: "domcontentloaded" });
  const follow = page.getByRole("button", { name: "LX simulation · Follow" });
  await expect(follow).toBeVisible();
  // Server-rendered buttons appear before hydration on a cold connection.
  await expect(page.getByLabel("LX bus Simulation")).toBeAttached({
    timeout: 15000,
  });
  const model = page.locator(".bus[data-bus-model]");
  await expect(model).toBeVisible({ timeout: 15000 });
  await page.mouse.move(195, 240);
  await page.mouse.down();
  // Cross several simulated position frames before the first drag event.
  await page.waitForTimeout(240);
  await page.mouse.move(165, 240, { steps: 8 });
  await page.mouse.up();
  await page.waitForTimeout(1200);
  const x = (await model.boundingBox()).x;
  await expect
    .poll(async () => Math.abs((await model.boundingBox()).x - x))
    .toBeGreaterThan(5);
  await follow.tap();
  await expect
    .poll(async () => {
      const box = await model.boundingBox();
      return Math.abs(box.x + box.width / 2 - 195);
    })
    .toBeLessThan(3);
  await page.getByRole("button", { name: "Dark", exact: true }).tap();
  await expect(page.locator("main")).toHaveAttribute("data-dark", "true");
  expect(requests).toEqual([]);
});

test("All Campus follows a matched bus and drops the model for unknown patterns", async ({
  page,
}) => {
  const calls = await setup(page, "All Campus", "2026-12-25");
  const bus = {
    time: 1000,
    point: [-74.4394, 40.52433],
    route: "All Campus",
    pattern: 0,
    id: "campus",
    label: "sample",
  };
  await emit(page, "snapshot", {
    ...snapshot,
    buses: { ...gps, buses: [bus] },
  });
  const pin = page.getByLabel("All Campus bus sample");
  await expect(pin).toBeVisible();
  await expect(pin).not.toHaveAttribute("data-bus-model");
  await pin.tap();
  await expect(pin).toHaveAttribute("data-bus-model", "All Campus");
  await expect(page.locator(".bus-strip")).toContainText("All Campus#sample");
  await expect(page.locator(".bus-strip")).not.toContainText("min");
  await emit(page, "buses", {
    timestamp: 1015,
    now: 1015,
    buses: [{ ...bus, time: 1015, pattern: 999 }],
  });
  await expect(pin).not.toHaveAttribute("data-bus-model");
  await expect(pin).toBeVisible();
  expect(calls).toEqual([]);
});

test("nearby buses share the map and refresh signs on reassignment", async ({
  page,
  browserName,
}) => {
  const calls = await setup(page, null);
  const bus = {
    time: 1000,
    point: [-74.4394, 40.52433],
    route: "LX",
    pattern: 0,
    id: "a",
    label: "first",
  };
  const other = {
    ...bus,
    point: [-74.4393, 40.52443],
    route: "B",
    id: "b",
    label: "second",
  };
  await emit(page, "snapshot", {
    ...snapshot,
    buses: { ...gps, buses: [bus, other] },
  });
  const pin = page.getByLabel("LX bus first");
  await expect(pin).toBeVisible();
  for (let i = 0; i < 7 && !(await pin.getAttribute("data-bus-model")); i++) {
    const box = await pin.boundingBox();
    const x = box.x + box.width / 2,
      y = box.y + box.height;
    if (browserName === "webkit") {
      // Mobile WebKit has no mouse wheel. Double-tap empty map alongside
      // the two overlapping, selectable markers.
      const [left, top] = await page.evaluate(
        ([x, y]) => {
          for (let r = 12; r < 120; r += 4)
            for (const [u, v] of [
              [x, y + r],
              [x - r, y],
              [x + r, y],
              [x, y - r],
            ])
              if (document.elementFromPoint(u, v)?.tagName === "CANVAS")
                return [u, v];
          throw Error("No map point near the bus");
        },
        [x, y],
      );
      await page.touchscreen.tap(left, top);
      await page.touchscreen.tap(left, top);
    } else {
      await page.mouse.move(x, y + 3);
      await page.mouse.wheel(0, -500);
    }
    await page.waitForTimeout(480);
  }
  await expect(pin).toHaveAttribute("data-bus-model", "LX");
  await expect(page.getByLabel("B bus second")).toHaveAttribute(
    "data-bus-model",
    "B",
  );
  await emit(page, "buses", {
    timestamp: 1015,
    now: 1015,
    buses: [
      { ...bus, time: 1015 },
      { ...other, time: 1015, route: "REXL" },
    ],
  });
  await expect(page.getByLabel("REXL bus second")).toHaveAttribute(
    "data-bus-model",
    "REXL",
  );
  await expect(pin).toHaveAttribute("data-bus-model", "LX");
  expect(calls).toEqual([]);
});

test("phone bus view keeps the map clear, expands on swipe and restores the prior view", async ({
  page,
}) => {
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.setViewportSize({ width: 320, height: 568 });
  await setup(page, null);
  const report = {
    ...gps,
    buses: [
      {
        time: 1000,
        point: [-74.4394, 40.52433],
        route: "LX",
        pattern: 0,
        id: "fixture",
        label: "2742",
      },
    ],
  };
  await emit(page, "snapshot", { ...snapshot, buses: report });
  const pin = page.getByLabel("LX bus 2742");
  await expect(pin).toBeVisible();
  const beforePan = await pin.boundingBox();
  await page.mouse.move(170, 248);
  await page.mouse.down();
  await page.mouse.move(192, 268, { steps: 10 });
  // Hold at the destination. A fast synthetic fling can throw the marker
  // outside the 320px viewport before this test has a chance to tap it.
  await page.waitForTimeout(280);
  await page.mouse.up();
  await expect(pin).toBeInViewport();
  const original = await pin.boundingBox();
  expect(original.x - beforePan.x).toBeGreaterThan(10);
  await pin.tap();
  await expect(pin).toHaveAttribute("data-bus-model", "LX", { timeout: 12000 });
  await expect(page.getByLabel("Point map north")).toBeVisible();
  await expect(page.locator(".watch-line")).toHaveText("LX");
  await expect(page.locator(".sheet")).toContainText("#2742");
  await expect(page.locator(".station:visible")).toHaveCount(0);
  await expect(page.locator(".sheet .row")).toHaveCount(0);
  const bar = page.getByLabel("Show bus details");
  const box = await bar.boundingBox();
  expect(box.height).toBeLessThan(57);
  await page.mouse.move(box.x + 100, box.y + 30);
  await page.mouse.down();
  await page.mouse.move(box.x + 100, box.y - 60, { steps: 8 });
  await page.mouse.up();
  await expect(page.locator(".sheet h1")).toContainText("LX · Bus 2742");
  await expect(page.locator(".sheet")).toContainText(
    "Livingston Plaza · 3 min",
  );
  await page.getByRole("button", { name: "Close", exact: true }).tap();
  await expect(bar).toBeVisible();
  await page.getByLabel("Point map north").tap();
  await expect
    .poll(() =>
      page
        .locator(".bus-compass")
        .evaluate((el) => getComputedStyle(el).transform),
    )
    .toBe("matrix(1, 0, 0, 1, 0, 0)");
  await page.getByLabel("Exit bus view").tap();
  await expect(
    page.getByRole("button", { name: "LX", exact: true }),
  ).toHaveAttribute("aria-pressed", "false");
  await expect
    .poll(async () => {
      const restored = await pin.boundingBox();
      return Math.hypot(restored.x - original.x, restored.y - original.y);
    })
    .toBeLessThan(2);
  expect(errors).toEqual([]);
});

test("two-finger orbit and pinch keep the selected bus centered", async ({
  page,
  browserName,
}) => {
  test.skip(browserName !== "chromium", "Touch input protocol");
  await setup(page);
  const bus = {
    time: 1000,
    point: [-74.4394, 40.52433],
    route: "LX",
    pattern: 0,
    id: "fixture",
    label: "orbit",
  };
  await emit(page, "snapshot", {
    ...snapshot,
    buses: { ...gps, buses: [bus] },
  });
  const pin = page.getByLabel("LX bus orbit");
  await pin.tap();
  await expect(pin).toHaveAttribute("data-bus-model", "LX", { timeout: 12000 });
  const compass = page.locator(".bus-compass");
  const angle = () =>
    compass.evaluate((n) => new DOMMatrix(getComputedStyle(n).transform).a);
  const initial = await angle();
  const cdp = await page.context().newCDPSession(page);
  for (let i = 0; i <= 16; i++) {
    const r = 68 + i * 2,
      a = i * 0.058;
    await cdp.send("Input.dispatchTouchEvent", {
      type: i === 0 ? "touchStart" : "touchMove",
      touchPoints: [-1, 1].map((d, k) => ({
        id: k + 1,
        x: 195 + Math.cos(a) * d * r,
        y: 422 + Math.sin(a) * d * r,
      })),
    });
    await page.waitForTimeout(30);
  }
  await cdp.send("Input.dispatchTouchEvent", {
    type: "touchEnd",
    touchPoints: [],
  });
  await page.waitForTimeout(900);
  const after = await angle();
  expect(Math.abs(after - initial)).toBeGreaterThan(0.08);
  await emit(page, "buses", {
    now: 1015,
    timestamp: 1015,
    buses: [{ ...bus, time: 1015, point: [-74.43899, 40.52476] }],
  });
  await page.waitForTimeout(1800);
  expect(Math.abs((await angle()) - after)).toBeLessThan(0.02);
  await expect(page.getByLabel("Follow bus")).toHaveCount(0);
  const box = await pin.boundingBox();
  expect(Math.abs(box.x + box.width / 2 - 195)).toBeLessThan(3);
});

test("a phone shows candidate exteriors, preserves electric labels, and removes paint on a conflicting identity", async ({
  page,
}) => {
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.setViewportSize({ width: 320, height: 568 });
  const calls = await setup(page, "All Campus", "2026-12-25");
  const bus = {
    route: "All Campus",
    id: "sample-ev",
    label: "4058",
    identity: "paired",
    point: [-74.4394, 40.52433],
    pattern: 0,
    time: 1000,
  };
  const report = (time, change) => ({
    timestamp: time,
    now: time,
    buses: [{ ...bus, time, ...change }],
  });
  await emit(page, "snapshot", { ...snapshot, buses: report(1000) });
  const pin = page.locator(".bus");
  await pin.tap();
  await expect(pin).toHaveAttribute("data-bus-variant", "electric", {
    timeout: 12000,
  });
  await expect(pin).toHaveAttribute("data-bus-number", "4058");
  await expect(page.locator(".bus-strip")).toContainText("#4058");
  await expect(page.locator(".bus-strip")).not.toContainText("4058E");
  await page.getByLabel("Show bus details").tap();
  await expect(page.locator(".bus-type")).toHaveText(
    "Likely Gillig electric · Illustrative exterior",
  );
  await emit(page, "buses", report(1015, { identity: "conflict" }));
  await expect(pin).toHaveAttribute("data-bus-variant", "generic");
  await expect(pin).not.toHaveAttribute("data-bus-number");
  await expect(page.locator(".bus-type")).toContainText(
    "Fleet identity uncertain",
  );
  await emit(page, "buses", report(1030));
  await expect(pin).toHaveAttribute("data-bus-number", "4058");
  await emit(
    page,
    "buses",
    report(1045, { label: "2501", identity: undefined }),
  );
  await expect(pin).toHaveAttribute("data-bus-variant", "generic");
  await expect(page.locator(".sheet h1")).toContainText("2501");
  await page.getByLabel("Collapse panel").tap();
  await page.getByLabel("Exit bus view").tap();
  await page.waitForTimeout(550);
  await page.getByLabel("All Campus bus 2501").tap();
  await expect(pin).toHaveAttribute("data-bus-variant", "xd40-silver");
  await expect(pin).toHaveAttribute("data-bus-number", "2501");
  await page.emulateMedia({ colorScheme: "dark" });
  await expect(page.locator("main")).toHaveAttribute("data-dark", "true");
  await expect(pin).toHaveAttribute("data-bus-variant", "xd40-silver");
  await emit(page, "buses", report(1060, { label: null, identity: undefined }));
  await expect(pin).toHaveAttribute("data-bus-variant", "generic");
  await expect(pin).not.toHaveAttribute("data-bus-number");
  await expect(page.locator(".bus-strip")).not.toContainText("2501");
  await emit(page, "buses", { timestamp: 1075, now: 1075, buses: [] });
  await expect(page.locator(".bus-strip")).toContainText("GPS unavailable");
  expect(
    await page
      .locator(".bus-strip .handle")
      .evaluate((n) => n.scrollWidth <= n.clientWidth),
  ).toBe(true);
  expect(errors).toEqual([]);
  expect(calls).toEqual([]);
});

test("repeated close-ups reuse the map renderer and release the previous number texture", async ({
  page,
}) => {
  // Isolate WebGL resource counts from variable tile content and latency.
  await page.route("https://tiles.openfreemap.org/**", (r) => {
    const headers = { "access-control-allow-origin": "*" };
    return new URL(r.request().url()).pathname === "/planet"
      ? r.fulfill({
          headers,
          json: {
            tilejson: "3.0.0",
            tiles: ["https://tiles.openfreemap.org/test/{z}/{x}/{y}.pbf"],
            maxzoom: 14,
          },
        })
      : r.fulfill({ headers, status: 204, body: "" });
  });
  await page.addInitScript(() => {
    const counts = (window.resources = { paints: 0, shadowUploads: 0 });
    const gl = WebGL2RenderingContext.prototype;
    const paints = new WeakSet();
    // Track only our two canvas uploads. The vector map initializes some
    // of its own textures asynchronously even when its base tiles are blank.
    for (const name of ["texImage2D", "texSubImage2D"]) {
      const upload = gl[name];
      gl[name] = function (...args) {
        const source = args.at(-1);
        if (source instanceof HTMLCanvasElement) {
          if (source.width === 96 && source.height === 320)
            counts.shadowUploads++;
          if (source.width === 1024 && source.height === 1024) {
            const texture = this.getParameter(this.TEXTURE_BINDING_2D);
            if (texture && !paints.has(texture)) {
              paints.add(texture);
              counts.paints++;
            }
          }
        }
        return upload.apply(this, args);
      };
    }
    const remove = gl.deleteTexture;
    gl.deleteTexture = function (texture) {
      if (paints.delete(texture)) counts.paints--;
      return remove.call(this, texture);
    };
  });
  await page.emulateMedia({ reducedMotion: "reduce" });
  const calls = await setup(page);
  for (let i = 0; i < 6; i++) {
    const label = i % 2 ? "2501" : "4058";
    const time = 1000 + i;
    const bus = {
      label,
      id: "sample-" + i,
      route: "LX",
      pattern: 0,
      point: [-74.43899, 40.52476],
      time,
    };
    await emit(page, "snapshot", {
      ...snapshot,
      buses: { now: time, timestamp: time, buses: [bus] },
    });
    const pin = page.getByLabel("LX bus " + label);
    await pin.tap();
    await expect(pin).toHaveAttribute("data-bus-number", label);
    await expect(pin).toHaveAttribute(
      "data-bus-variant",
      i % 2 ? "xd40-silver" : "electric",
    );
    expect(await page.evaluate(() => window.resources)).toEqual({
      paints: 1,
      shadowUploads: 1,
    });
    await page.getByLabel("Exit bus view").tap();
    await expect(pin).not.toHaveAttribute("data-bus-model");
    await expect(page.locator("canvas")).toHaveCount(1);
    expect(await page.evaluate(() => window.resources)).toEqual({
      paints: 0,
      shadowUploads: 1,
    });
  }
  expect(calls).toEqual([]);
});
