import { test, expect } from "@playwright/test";
import { existsSync, readFileSync } from "node:fs";
import { terrainIndex } from "../app/terrain.ts";
import { neighborhood } from "../app/landmarks.ts";
import network from "../app/gtfs.json" with { type: "json" };

const index = "/rulive/" + neighborhood + ".bin";
const ground = "/rulive/" + terrainIndex + ".bin";
const staged = existsSync("public" + index) && existsSync("public" + ground);
const plaza = [-74.43865, 40.52512];
const away = [-74.44994, 40.50126];
const stamp = 1000;

// The route and geometry are real. Feed and empty basemap tiles are local
// fixtures so none of these failure tests exercise an external provider.
async function open(
  page,
  { route = "LX", point = plaza, intercept, saveData = false } = {},
) {
  const files = [],
    errors = [],
    provider = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.route("**/*", (r) => {
    const url = new URL(r.request().url());
    if (url.hostname === "tiles.openfreemap.org") {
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
    if (url.pathname.startsWith("/api/")) {
      provider.push(url.pathname);
      return r.abort();
    }
    if (url.pathname.startsWith("/rulive/")) {
      files.push(url.pathname);
      if (intercept) return intercept(r, url.pathname);
    }
    return r.continue();
  });
  const day = route === "LX" ? "2026-12-18" : "2026-12-25";
  await page.clock.setFixedTime(new Date(day + "T17:00:00Z"));
  await page.addInitScript(
    ({ saveData }) => {
      localStorage.setItem("auto-location", "off");
      if (saveData)
        Object.defineProperty(navigator, "connection", {
          value: { saveData: true },
        });
      window.EventSource = class extends EventTarget {
        constructor() {
          super();
          window.feed = this;
        }
        close() {}
      };
    },
    { saveData },
  );
  await page.goto("/");
  await page.getByRole("button", { name: route, exact: true }).tap();
  await page.waitForFunction(() => window.feed !== undefined);
  const fix = {
    id: "sample",
    time: stamp,
    route,
    pattern: 0,
    label: "2742",
    point,
  };
  const report = { timestamp: stamp, now: stamp };
  await page.evaluate(
    (data) =>
      window.feed.dispatchEvent(
        new MessageEvent("snapshot", { data: JSON.stringify(data) }),
      ),
    {
      version: network.sha256,
      buses: { ...report, buses: [fix] },
      arrivals: { ...report, arrivals: [] },
    },
  );
  const bus = page.getByLabel(route + " bus 2742", { exact: true });
  await expect(bus).toBeVisible();
  expect(files).toEqual([]);
  await bus.tap();
  await expect(bus).toHaveAttribute("data-bus-model", route, {
    timeout: 12000,
  });
  const canvas = page.locator(".maplibregl-canvas");
  async function close() {
    await page.getByLabel("Exit bus view").tap();
    await expect(bus).not.toHaveAttribute("data-bus-model");
    await expect(canvas).not.toHaveAttribute("data-landmarks");
    await expect(canvas).not.toHaveAttribute("data-terrain");
    await expect(page.locator("canvas")).toHaveCount(1);
    expect(errors).toEqual([]);
    expect(provider).toEqual([]);
  }
  return { bus, canvas, files, close };
}

test("a mismatched campus pack leaves the bus, touch controls and details available", async ({
  page,
}) => {
  const { canvas, files, close } = await open(page, {
    intercept: (r) => r.fulfill({ status: 200, body: "wrong build" }),
  });
  await expect.poll(() => files.length).toBe(1);
  await page.getByLabel("Show bus details").tap();
  await expect(page.locator(".sheet")).toContainText("2742");
  await expect(canvas).not.toHaveAttribute("data-landmarks");
  expect(files).toEqual([index]);
  await close();
});

test("away from Livingston no campus models are requested", async ({
  page,
}) => {
  const { files, close } = await open(page, {
    route: "All Campus",
    point: away,
  });
  await close();
  expect(files).toEqual([]);
});

test.describe("private Livingston assets", () => {
  test.skip(!staged, "Stage the reviewed private catalog first");
  test.describe("compact phone", () => {
    test.use({ viewport: { width: 320, height: 568 }, deviceScaleFactor: 2 });
    test("keeps axle support within six cells and restores the overview resolution", async ({
      page,
    }) => {
      const { canvas, bus, close } = await open(page);
      const ratio = () => canvas.evaluate((el) => el.width / el.clientWidth);
      await expect(bus).toHaveAttribute("data-support", "axles");
      await expect(canvas).toHaveAttribute("data-terrain", /^[1-6]$/);
      expect([1.5, 1.75]).toContain(await ratio());
      await close();
      await expect.poll(ratio).toBeCloseTo(2, 1);
    });
  });

  test("All Campus at the Plaza loads on demand, survives theme change and releases on exit", async ({
    page,
  }) => {
    const { canvas, files, bus, close } = await open(page, {
      route: "All Campus",
    });
    await expect(canvas).toHaveAttribute("data-landmarks", "11");
    await expect(canvas).toHaveAttribute("data-facades", /417[78]/);
    expect(files[0]).toBe(index);
    await expect(canvas).toHaveAttribute("data-terrain", /^[1-9]/);
    await expect(bus).toHaveAttribute("data-support", "axles");
    expect(files.length).toBeLessThanOrEqual(15);
    await page.emulateMedia({ colorScheme: "dark" });
    await expect(page.locator("main")).toHaveAttribute("data-dark", "true");
    await expect(bus).toHaveAttribute("data-bus-model", "All Campus");
    await expect(bus).toHaveAttribute("data-support", "axles");
    await expect(canvas).toHaveAttribute("data-facades", /417[78]/);
    await close();
  });
  test("ground index failure preserves the route, buildings and selected bus", async ({
    page,
  }) => {
    const { files, canvas, bus, close } = await open(page, {
      intercept: (r, path) =>
        path === ground
          ? r.fulfill({ status: 200, body: "mismatched index" })
          : r.continue(),
    });
    await expect.poll(() => files.includes(ground)).toBe(true);
    await expect(canvas).toHaveAttribute("data-facades", /4177/);
    await page.waitForTimeout(450);
    await expect(canvas).not.toHaveAttribute("data-terrain");
    await expect(bus).toHaveAttribute("data-bus-model", "LX");
    expect(files.filter((f) => f === ground)).toHaveLength(1);
    await close();
  });
  test("a damaged Plaza tile drops only that cell and never invents road support", async ({
    page,
  }) => {
    const raw = readFileSync("public" + ground);
    const manifest = JSON.parse(
      raw.toString("utf8", 8, 8 + raw.readUInt32LE(4)),
    );
    const hash = manifest.tiles.find(([x, z]) => !x && !z)[2];
    const tile = "/rulive/" + hash + ".bin";
    const { files, canvas, bus, close } = await open(page, {
      intercept: (r, path) =>
        path === tile
          ? r.fulfill({ status: 200, body: "wrong cell" })
          : r.continue(),
    });
    await expect.poll(() => files.includes(tile)).toBe(true);
    await expect(canvas).toHaveAttribute("data-terrain", /^[1-9]/);
    await expect(bus).toHaveAttribute("data-support", "flat");
    await expect(canvas).toHaveAttribute("data-facades", /4177/);
    expect(files.filter((path) => path === tile)).toHaveLength(1);
    await close();
  });

  test("a late elevation grid cannot restore a released terrain layer", async ({
    page,
  }) => {
    let release;
    const pending = new Promise((r) => {
      release = r;
    });
    const { files, canvas, close } = await open(page, {
      intercept: async (r, path) => {
        if (path === ground) await pending;
        return r.continue();
      },
    });
    try {
      await expect.poll(() => files.includes(ground)).toBe(true);
      await close();
    } finally {
      release();
    }
    await page.waitForTimeout(350);
    await expect(canvas).not.toHaveAttribute("data-terrain");
  });
  test("occlusion at the Business School keeps the bus visible beneath the span", async ({
    page,
  }) => {
    const { canvas, close } = await open(page, {
      point: [-74.44055, 40.52315],
    });
    await expect(canvas).toHaveAttribute("data-facades", /4181/);
    await expect(canvas).toHaveAttribute("data-faded", /4181/);
    await expect(page.getByLabel("LX bus 2742")).toHaveAttribute(
      "data-support",
      "axles",
    );
    await close();
  });
  for (const saveData of [true, false])
    test(
      saveData
        ? "data saver keeps the compact tier only"
        : "individual facade errors keep the neighborhood and never loop",
      async ({ page }) => {
        const { canvas, files, close } = await open(page, {
          saveData,
          intercept: (r, path) =>
            path === index ? r.continue() : r.fulfill({ status: 503 }),
        });
        await expect(canvas).toHaveAttribute("data-landmarks", "11");
        if (!saveData) await expect.poll(() => files.length).toBeGreaterThan(1);
        await page.waitForTimeout(420);
        await expect(canvas).toHaveAttribute("data-facades", "");
        if (saveData) expect(files).toEqual([index]);
        expect(new Set(files).size).toBe(files.length);
        await close();
      },
    );
  test("closing during a slow fetch cannot resurrect a detached layer", async ({
    page,
  }) => {
    let release;
    const wait = new Promise((resolve) => {
      release = resolve;
    });
    const { canvas, files, close } = await open(page, {
      intercept: async (r) => {
        await wait;
        await r.continue();
      },
    });
    try {
      await expect.poll(() => files.length).toBe(1);
      await close();
    } finally {
      release();
    }
    await page.waitForTimeout(360);
    await expect(canvas).not.toHaveAttribute("data-landmarks");
    expect(files).toEqual([index]);
  });
});
