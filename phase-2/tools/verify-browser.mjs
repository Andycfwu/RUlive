import { chromium } from "playwright-core";
import { pathToFileURL } from "node:url";
import assert from "node:assert/strict";
import { existsSync } from "node:fs";
const chrome = process.env.CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
// Separate sessions keep software WebGL memory bounded on small Macs.
const target = process.argv[2];
const modes = target ? [target] : ["desktop", "mobile"];
for (const mode of modes) {
  assert(["desktop", "mobile"].includes(mode));
  const browser = await chromium.launch({
    headless: true,
    executablePath: existsSync(chrome) ? chrome : undefined,
    args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"],
  });
  try {
    const tab = await browser.newPage({
      viewport: mode === "desktop" ? { width: 1440, height: 900 } : { width: 390, height: 844 },
      reducedMotion: "reduce",
      offline: true,
    });
    const errors = [];
    tab.on("crash", () => console.log("Chrome page crashed"));
    tab.on("close", () => console.log("Closed page"));
    browser.on("disconnected", () => console.log("Disconnected"));
    tab.on("console", (m) => {
      if (m.type() === "error") errors.push(m.text());
    });
    tab.on("pageerror", (e) => errors.push(e.message));
    tab.on("request", (r) => {
      if (/^https?:/.test(r.url())) errors.push(r.url());
    });
    await tab.goto(pathToFileURL("RuLive.html").href);
    await tab.waitForSelector("#scene[data-ready=true]", { timeout: 25000 }).catch((err) => {
      throw Error(errors.join("; ") || err);
    });
    const snap = async (k) => {
      await tab.evaluate(
        () => new Promise((res) => requestAnimationFrame(() => requestAnimationFrame(() => res()))),
      );
      await tab.screenshot({ path: "build/web-" + k + ".png" });
      console.log("Checked", k);
    };
    const click = (s) => tab.locator(s).click();
    if (mode === "desktop") {
      await snap("plaza");
      for (const [shortcut, key] of [
        ["8", "CourtB"],
        ["9", "CourtC"],
      ]) {
        await tab.keyboard.press(shortcut);
        await snap(key);
        assert.equal(await tab.locator("#scene").getAttribute("data-camera"), key);
      }
      await click("#layers");
      await click("#street");
      await tab.keyboard.press("Escape");
      await snap("court-structure");
      await click("#layers");
      await click("#street");
      await tab.keyboard.press("Escape");
      await click('[data-key="Cinema"]');
      await snap("cinema");
      await click("#layers");
      await click('[data-mode="ground"]');
      await click("#gis");
      await snap("outlines");
      assert.equal(await tab.locator("#scene").getAttribute("data-mode"), "ground");
      await click('[data-mode="mass"]');
      await snap("mass");
      await click('[data-mode="study"]');
      await click("#review");
      await click("#trees");
      assert.equal(await tab.isChecked("#review"), true);
      assert.equal(await tab.isChecked("#trees"), false);
      await tab.keyboard.press("Escape");
      await tab.mouse.move(510, 350);
      await tab.mouse.down();
      await tab.mouse.move(626, 410, { steps: 3 });
      await tab.mouse.up();
      await click("#plus");
      await click("#minus");
      await click("#north");
      await click("#reset");
      await tab.keyboard.press("4");
      await snap("shelter");
    } else {
      await tab.keyboard.press("1");
      await snap("phone");
      await click("#help");
      assert(await tab.isVisible("#guide"));
      await tab.keyboard.press("Escape");
      await click('[data-key="Garden"]');
      await snap("garden-mobile");
      for (const key of ["Tower", "Overview", "Site"]) {
        console.log("Selecting", key);
        await click('[data-key="' + key + '"]');
        assert.equal(await tab.locator('#shots [aria-pressed="true"]').getAttribute("data-key"), key);
      }
      await snap("plan-mobile");
      for (const letter of ["B", "C"]) {
        await click('#labels [data-id="' + letter + '"]');
        await snap("mobile-" + letter);
        assert.equal(await tab.locator("#scene").getAttribute("data-camera"), "Court" + letter);
        await tab.keyboard.press("7");
      }
      for (const key of ["Cinema", "Shelter"]) {
        await click('#labels [data-id="' + key + '"]');
        assert.equal(await tab.locator('#shots [aria-pressed="true"]').getAttribute("data-key"), key);
        await tab.keyboard.press("7");
      }
      await tab.emulateMedia({ reducedMotion: "no-preference" });
      await tab.reload();
      await tab.waitForSelector("#scene[data-ready=true]");
      await tab.keyboard.press("3");
      await tab.waitForFunction(() => document.getElementById("scene").dataset.camera === "Cinema");
      await snap("animated-cinema");
    }
    assert.deepEqual(errors, []);
    console.log("Offline viewer passed", mode);
  } finally {
    await browser.close();
  }
}
