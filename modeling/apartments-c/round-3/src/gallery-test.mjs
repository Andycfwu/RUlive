import { chromium } from "../../../../phase-3a/node_modules/playwright-core/index.mjs";
import { pathToFileURL } from "node:url";
import assert from "node:assert/strict";
let b = await chromium.launch({
  executablePath:
    process.env.CHROME ||
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
});
try {
  let p = await b.newPage();
  await p.goto(pathToFileURL("previews/index.html").href);
  let buttons = await p.locator("button").all();
  assert.equal(buttons.length, 11);
  for (let btn of buttons) {
    await btn.click();
    await p.evaluate(async () => {
      for (const im of document.images) {
        await im.decode();
        if (im.naturalWidth !== (im.src.includes("/Garden") ? 2000 : 1440)) throw Error(im.src);
      }
    });
  }
  await p.locator("input").press("End");
  assert.equal(
    await p.locator("#line").evaluate((el) => el.style.left),
    "100%",
  );
  console.log("11 pairs decoded, comparison slider passed");
} finally {
  await b.close();
}
