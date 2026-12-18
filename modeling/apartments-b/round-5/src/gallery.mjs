import { chromium } from "../../.work/node_modules/playwright-core/index.mjs";
import assert from "node:assert/strict";
const browser = await chromium.launch({ executablePath: process.env.CHROME });
try {
  for (const width of [1280, 390]) {
    const page = await browser.newPage({ viewport: { width, height: 900 }, offline: true });
    await page.goto(new URL("../previews/index.html", import.meta.url).href);
    for (const id of await page.locator("option").evaluateAll((els) => els.map((e) => e.value))) {
      await page.selectOption("#shots", id);
      await page.waitForFunction((id) => document.querySelector("img").src.includes(id + "-"), id);
      for (const [i, m] of (await page.locator("#modes button").all()).entries()) {
        await m.click();
        assert.equal(await page.locator("#pair img").count(), i ? 1 : 2);
        await page.evaluate(async () => Promise.all([...document.images].map((img) => img.decode())));
        assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
      }
    }
    await page.close();
    console.log(width, "passed");
  }
} finally {
  await browser.close();
}
