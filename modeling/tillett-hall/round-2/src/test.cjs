const {
    chromium,
  } = require("../../../../phase-3a/node_modules/playwright-core"),
  { pathToFileURL } = require("url"),
  fs = require("fs"),
  assert = require("assert");
(async () => {
  const b = await chromium.launch({
    executablePath:
      process.env.CHROME ||
      process.env.HOME +
        "/Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell",
  });
  try {
    const p = await b.newPage(),
      urls = [];
    await p.goto(pathToFileURL("previews/index.html").href);
    for (let el of await p.locator("button").all()) {
      await el.click();
      const n = await p.locator("option").count();
      for (let i = 0; i < n; i++) {
        if (n > 1) await p.locator("select").selectOption({ index: i });
        for (const item of await p.locator("img").all())
          urls.push(
            await item.evaluate(async (a) => {
              await a.decode();
              return a.src.split("/").pop();
            }),
          );
      }
    }
    assert.deepEqual(
      urls.sort(),
      fs
        .readdirSync("previews")
        .filter((f) => /\.(png|jpg)$/.test(f))
        .sort(),
    );
    console.log(urls.length, "previews decoded");
  } finally {
    await b.close();
  }
})();
