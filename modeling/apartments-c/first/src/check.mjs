import { chromium } from "../../../phase-3a/node_modules/playwright-core/index.mjs";
import fs from "node:fs";
const block = process.argv.includes("block");
const b = await chromium.launch({
  executablePath:
    process.env.CHROME ||
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  args: ["--enable-unsafe-swiftshader", "--use-angle=swiftshader"],
});
try {
  const p = await b.newPage();
  p.on("console", (m) => console.log(m.text().slice(0, 450)));
  await p.route("http://local/**", (r) => {
    const f = r.request().url().split("/").pop();
    if (!f)
      return r.fulfill({
        contentType: "text/html",
        body: '<body><script src="render.js"></script>',
      });
    return r.fulfill({
      path: {
        "old.glb": "../../phase-3a/assets/Livingston-Plaza.glb",
        "model.glb": "model.glb",
        "render.js": ".work/render.js",
      }[f],
    });
  });
  await p.goto("http://local/");
  let keys = await p.evaluate((x) => start(x), block);
  for (const k of keys) {
    if (process.argv.length > 3 && !process.argv.includes(k)) continue;
    for (const next of block ? [false] : [true]) {
      let png = await p.evaluate((a) => draw(...a), [k, next]);
      fs.writeFileSync(
        "previews/" + k + (next ? "" : "-before") + ".png",
        Buffer.from(png.split(",")[1], "base64"),
      );
      console.log(k);
    }
  }
} finally {
  await b.close();
}
