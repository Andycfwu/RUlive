const fs = require("fs"),
  base = "../../../phase-3a/node_modules/",
  { chromium } = require("../" + base + "playwright-core");
const block = process.argv.includes("block");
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
        ? route.fulfill({ path: n === "model.glb" ? n : "studies/" + n })
        : route.fulfill({ contentType: "text/html", body: "<body></body>" });
    });
    await p.goto("http://local/");
    await p.addScriptTag({ path: ".work/app.js" });
    const load = (id, file) =>
      p.evaluate(([a, c]) => window.load(a, c + ".glb"), [id, file]);
    await load("main", block ? "block" : "model");
    await load("ground", "ground");
    const shot = async (k, tag = "") => {
      let f = "previews/" + k + (block ? "-mass" : tag) + ".png";
      fs.writeFileSync(
        f,
        Buffer.from(
          await p.evaluate(([x, y]) => window.render(x, y), [k, tag]),
          "base64",
        ),
      );
      console.log(f);
    };
    for (let k of [
      "Towers",
      "Carr",
      "Junction",
      "UnderNW",
      "ReverseNW",
      "Circle",
      "SE",
      "Roof",
      "Parking",
      "ReverseSW",
    ])
      await shot(k);
    if (!block) {
      await load("Portico", "Portico");
      for (let k of ["UnderNW", "ReverseNW", "Carr", "Along", "Back"])
        await shot(k, "Portico");
      for (let s of ["Canopy", "Loading", "Enclosed", "Door", "Sign"]) {
        await load(s, s);
        if (["Door", "Sign"].includes(s)) await shot(s);
        else
          for (let k of ["Parking", "ReverseSW", "UnderSW", "BackSW"])
            await shot(k, s);
      }
    }
  } finally {
    await b.close();
  }
})();
