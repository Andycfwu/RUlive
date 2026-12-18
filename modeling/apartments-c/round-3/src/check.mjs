import { chromium } from "../../../../phase-3a/node_modules/playwright-core/index.mjs";
import fs from "node:fs";
const motion = process.argv.includes("motion");
const block = process.argv.includes("block");
const shell =
  process.env.HOME +
  "/Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell";
const b = await chromium.launch({
  executablePath:
    process.env.CHROME ||
    (fs.existsSync(shell) ? shell : null) ||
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
        "old.glb": "../../../master-round-2/assets/RuLive-Master.glb",
        "first.glb": "../model.glb",
        "model.glb": "model.glb",
        "render.js": ".work/render.js",
      }[f],
    });
  });
  await p.addInitScript((m) => (window.moving = m), motion);
  await p.goto("http://local/");
  let keys = await p.evaluate(([x, m]) => start(x, m), [block, motion]);
  for (const k of keys) {
    if (process.argv.length > 3 && !process.argv.includes(k)) continue;
    for (let i = 0; i < (motion ? 48 : 1); i++) {
      const dest = motion
        ? ".work/" + k + String(i).padStart(2, "0") + ".jpg"
        : (process.env.STILLS || "previews") +
          "/" +
          k +
          (block ? "-before" : "") +
          ".png";
      if (process.env.RESUME && fs.existsSync(dest)) continue;
      const png = await p.evaluate((a) => draw(...a), [k, true, i]);
      fs.writeFileSync(dest, Buffer.from(png.split(",")[1], "base64"));
      console.log(dest);
    }
  }
} finally {
  await b.close();
}
