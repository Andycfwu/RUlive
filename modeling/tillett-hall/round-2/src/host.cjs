// Use the exact Round 5 audit viewer in memory. No preview grade or props.
const fs = require("node:fs"),
  path = require("node:path"),
  assert = require("node:assert/strict");
const { createHash } = require("node:crypto");
const root = path.resolve(__dirname, "../../../..");
const { chromium } = require(
  root + "/master-round-5/node_modules/playwright-core",
);
const read = (p) => fs.readFileSync(path.join(root, p));
const files = require("../../../round-6/review/exports.json").inputs.slice(
  0,
  1,
);
const models = files.map((f) => {
  const b = read(f.label);
  assert.equal(createHash("sha256").update(b).digest("hex"), f.sha256, f.label);
  return b.toString("base64");
});
const before = process.argv.includes("before");
models.push(
  fs
    .readFileSync(before ? "../round-1/model.glb" : "model.glb")
    .toString("base64"),
);
const audit = read("master-round-5/build/audit.html").toString();
const insertion = "t.scene.add(n.scene)";
assert(audit.includes(models[0]));
assert.equal(audit.split(insertion).length, 2);
const additions = models
  .slice(1)
  .map(
    (b) =>
      't.scene.add((await new Nr().parseAsync(Uint8Array.from(atob("' +
      b +
      '"),v=>v.charCodeAt(0)).buffer,"")).scene.children[0]),',
  )
  .join("");
const html = audit.replace(insertion, additions + insertion);
const shots = Object.fromEntries(
  Object.entries(require("../../../round-6/follow-up/cameras.json"))
    .filter(([k]) => k.startsWith("4146-"))
    .map(([k, { eye, target, fov }]) => [k, { eye, target, fov }]),
);
(async () => {
  const browser = await chromium.launch({
    executablePath:
      process.env.CHROMIUM ||
      process.env.HOME +
        "/Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell",
    args: ["--enable-unsafe-swiftshader", "--use-angle=swiftshader"],
  });
  try {
    const page = await browser.newPage({
      viewport: { width: 1024, height: 640 },
      offline: true,
      reducedMotion: "reduce",
    });
    const errors = [],
      results = {};
    page.on("pageerror", (e) => {
      errors.push(e.message);
      console.error(e.message.slice(0, 300));
    });
    await page.route("http://localhost/", (r) =>
      r.fulfill({ contentType: "text/html", body: html }),
    );
    await page.goto("http://localhost/", { timeout: 90000 });
    await page.waitForSelector('canvas[data-camera="Campus"]', {
      timeout: 60000,
    });
    await page.addStyleTag({
      content: "main > :not(canvas){display:none!important}",
    });
    for (const [key, cam] of Object.entries(shots)) {
      const shot = await page.evaluate(
        (args) => window.probe(args),
        [key, cam],
      );
      const err = Math.max(
        ...[...cam.eye, ...cam.target, cam.fov].map((v, i) =>
          Math.abs(v - [...shot.eye, ...shot.target, shot.fov][i]),
        ),
      );
      assert(err < 1e-5, key + " camera error " + err);
      results[key] = shot;
      await page.screenshot({
        path: path.join("previews", key + (before ? "-before" : "") + ".jpg"),
        quality: 94,
      });
      console.log(key, shot.mainPassTriangles);
    }
    assert.deepEqual(errors, []);
    fs.writeFileSync(
      before ? "cameras-before.json" : "cameras.json",
      JSON.stringify(results, null, 2) + "\n",
    );
  } finally {
    await browser.close();
  }
})().catch((e) => {
  console.error(e.message.slice(0, 400));
  process.exitCode = 1;
});
