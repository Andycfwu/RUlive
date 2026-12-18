import assert from "node:assert/strict";
import { pathToFileURL } from "node:url";
import { chromium } from "../.work/node_modules/playwright-core/index.mjs";
const browser = await chromium.launch({
  executablePath:
    process.env.CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
});
try {
  const page = await browser.newPage({ offline: true });
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("requestfailed", (r) => errors.push(r.url()));
  await page.goto(pathToFileURL("previews/index.html").href);
  const names = await page.locator("option").allTextContents();
  assert.equal(names.length, 14);
  for (const [width, height] of [
    [1360, 920],
    [390, 844],
  ]) {
    await page.setViewportSize({ width, height });
    for (let i = 0; i < names.length; i++) {
      await page.selectOption("#camera", { index: i });
      const ok = await page.evaluate(async () => {
        const shots = Array.from(document.images);
        await Promise.all(shots.map((im) => im.decode()));
        return (
          shots.every((im) => im.naturalWidth === 1480 && im.naturalHeight === 930) &&
          document.body.scrollWidth <= innerWidth
        );
      });
      assert(ok, names[i]);
    }
    await page.selectOption("#camera", { index: 0 });
    const mode = async (key) => page.click("[data-mode=" + key + "]");
    await mode("before");
    assert((await page.getAttribute("#open", "href")).endsWith("Door-before.png"));
    await mode("split");
    await page.focus("#wipe");
    const position = Number(await page.inputValue("#wipe"));
    await page.press("#wipe", "ArrowLeft");
    assert.equal(
      await page.evaluate(() => document.querySelector(".frame").style.getPropertyValue("--x")),
      String(position - 1) + "%",
    );
    await page.screenshot({ path: ".work/split-" + width + ".png" });
    await mode("after");
    assert((await page.getAttribute("#open", "href")).endsWith("Door-after.png"));
    console.log(width, "all 28 images and controls passed");
  }
  assert.deepEqual(errors, []);
  console.log("Chrome", browser.version());
} finally {
  await browser.close();
}
