// Run from the building folder. All build and browser data stays in .work.
import { readFileSync as read, writeFileSync as write, copyFileSync as copy } from "node:fs";
import { pathToFileURL } from "node:url";
import { build } from "../.work/node_modules/esbuild/lib/main.js";
import { chromium } from "../.work/node_modules/playwright-core/index.mjs";
const before = process.argv.includes("--baseline");
const src = "../../phase-3a/";
copy(src + "review/reflections.js", ".work/reflections.js");
const code = await build({
  stdin: { contents: read("src/viewer.js", "utf8"), resolveDir: process.cwd() + "/.work" },
  write: false,
  bundle: true,
  format: "iife",
  minify: true,
  target: "es2021",
});
const asset = read(before ? ".work/before.glb" : "model.glb").toString("base64");
const data = read(src + "assets/views.json", "utf8");
const html = ".work/" + (before ? "before" : "after") + ".html";
write(
  html,
  "<!doctype html><meta charset=utf-8><title>RUL_B review</title><style>body{margin:0;overflow:hidden}</style><body><script>const json=" +
    data +
    ',bytes="' +
    asset +
    '";' +
    code.outputFiles[0].text.replaceAll("</script", "<\\/script") +
    "</script>",
);
const browser = await chromium.launch({
  executablePath:
    process.env.CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"],
});
const errors = [];
const shots = process.argv.slice(2).filter((x) => !x.startsWith("--"));
try {
  const page = await browser.newPage({ viewport: { width: 1480, height: 930 }, offline: true });
  page.on("console", (m) => {
    if (m.type() === "error") errors.push(m.text());
  });
  page.on("pageerror", (m) => errors.push(String(m)));
  page.on("request", (r) => {
    if (/^http/.test(r.url())) errors.push(r.url());
  });
  await page.goto(pathToFileURL(html).href);
  await page
    .waitForFunction(() => !!window.show, null, { timeout: 60000 })
    .catch((e) => {
      throw Error(errors.join("\n") || e);
    });
  for (const name of shots.length
    ? shots
    : [
        "Door",
        "Entry",
        "Shops",
        "Cinema",
        "Threshold",
        "Raking",
        "Corner",
        "Street",
        "CourtWall",
        "Reverse",
        "Passage",
        "Bay",
      ]) {
    if (process.argv.includes("--depth")) {
      // Perturb the near clipping plane to expose z-fighting with a fixed camera.
      for (const near of [0.16, 0.32]) {
        const png = await page.evaluate(
          ([camera, plane]) => window.show(camera, plane),
          [name, near],
        );
        write(".work/depth-" + name + "-" + near + ".png", Buffer.from(png.split(",")[1], "base64"));
      }
      continue;
    }
    const image = await page.evaluate((n) => window.show(n), name);
    write(
      "previews/" + name + (before ? "-before" : "-after") + ".png",
      Buffer.from(image.split(",")[1], "base64"),
    );
    console.log("Captured", name);
  }
  if (errors.length) throw Error(errors.join("\n"));
  console.log("Offline GLB browser pass", before ? "before" : "after");
} finally {
  await browser.close();
}
