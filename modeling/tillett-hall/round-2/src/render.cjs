const fs = require("fs"),
  base = "../../../phase-3a/node_modules/",
  { chromium } = require("../" + base + "playwright-core");
const before = process.argv.includes("before");
require("../" + base + "esbuild").buildSync({
  entryPoints: ["src/scene.js"],
  bundle: true,
  nodePaths: [require("path").resolve(base)],
  outfile: ".work/app.js",
});
(async () => {
  const b = await chromium.launch({
    executablePath:
      process.env.CHROME ||
      process.env.HOME +
        "/Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell",
    args: ["--enable-unsafe-swiftshader", "--use-angle=swiftshader"],
  });
  try {
    const p = await b.newPage();
    p.on("pageerror", console.error);
    await p.route("http://local/**", (route) => {
      let n = route.request().url().split("/").pop();
      return n
        ? route.fulfill({
            path:
              (before ? "../round-1/" : "") +
              (n === "model.glb" ? n : "studies/" + n),
          })
        : route.fulfill({ contentType: "text/html", body: "<body></body>" });
    });
    await p.goto("http://local/");
    await p.addScriptTag({ path: ".work/app.js" });
    const load = (id, file) =>
      p.evaluate(([a, c]) => window.load(a, c + ".glb"), [id, file]);
    await load("main", "model");

    async function shot(k, tag = "", delta = 0, dest = null) {
      let f =
        dest || "previews/" + k + tag + (before ? "-before" : "") + ".png";
      fs.writeFileSync(
        f,
        Buffer.from(
          await p.evaluate((a) => window.render(...a), [k, tag, delta]),
          "base64",
        ),
      );
      console.log(f);
    }
    if (!before) {
      await load("Pocket", "Pocket");
      for (let k of ["Steps", "SE"]) await shot(k, "Pocket");
    }
    if (process.argv.includes("pocket")) return;
    for (let k of [
      "Towers",
      "Carr",
      "SE",
      "Parking",
      "Band",
      "Soffit",
      "SoffitBack",
      "TowerDetail",
      "Glance",
      "Junction",
      "Top",
      "Central",
      "Low",
      "Recess",
      "Steps",
      "Circle",
      "Roof",
      "ReverseSW",
      "UnderNW",
      "ReverseNW",
    ])
      await shot(k);
    for (let tag of [
      "Sign",
      "Door",
      "Portico",
      "Canopy",
      "Loading",
      "Enclosed",
    ]) {
      await load(tag, tag);
      if (tag === "Sign" || tag === "Door") {
        await shot(tag);
        if (tag === "Door") await shot("Detail");
      } else
        for (let k of tag === "Portico"
          ? ["Along", "Back"]
          : ["UnderSW", "BackSW", "Parking", "ReverseSW"])
          await shot(k, tag);
    }
    if (!before) {
      await load("Minor", "Minor");
      await load("Strip", "Strip");
      for (let k of ["Top", "Low", "Roof"]) await shot(k, "Minor");
      await shot("Parking", "Strip");
    }
    if (!process.argv.includes("still"))
      for (let k of ["Glance", "Soffit", "Top"]) {
        for (let j = 0; j < 32; j++)
          await shot(
            k,
            "",
            (j / 31 - 0.5) * (k === "Glance" ? 2.8 : 4),
            ".work/" +
              k +
              (before ? "B" : "A") +
              String(j).padStart(2, "0") +
              ".png",
          );
      }
  } finally {
    await b.close();
  }
})();
