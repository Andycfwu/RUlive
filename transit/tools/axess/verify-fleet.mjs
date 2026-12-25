import { build } from "esbuild";
import { chromium } from "playwright";
import validator from "gltf-validator";
import { writeFile, mkdir, readFile } from "node:fs/promises";
import assert from "node:assert/strict";
import { fileURLToPath } from "node:url";
import { fleetAppearance, models } from "../../app/fleet.ts";
import { profile } from "./paint.mjs";
process.chdir(fileURLToPath(new URL(".", import.meta.url)));
const out = "../../.preview/axess";
await mkdir(out, { recursive: true });
const examples = [
  ["4058", "All Campus", "Gillig electric", 1],
  ["2501", "B", "New Flyer XD40 · silver", 1],
  ["12491", "EE", "Gillig diesel", -1],
  ["2742", "LX", "Axess · 2026", -1],
  ["2309", "Summer 2", "New Flyer XD40 · stripes", -1],
  ["2503", "LX", "New Flyer XD40 · panel", -1],
  ["2695", "A", "Axess · 2023", 1],
  ["2952", "Shuttle", "E-Z Rider II · blue", -1],
  ["4055E", "LX", "Gillig electric · suffix", 1],
  ["2508", "PSL", "New Flyer XD40", -1],
  ["2956", "Shuttle", "E-Z Rider II", 1],
  ["", "LX", "Unidentified bus", 1],
].map(([label, route, title, side]) => {
  const { variant } = fleetAppearance([{ id: "example", label }]).get(
    "example",
  );
  return { label, route, title, side, variant };
});
assert.deepEqual(
  new Set(examples.map((e) => e.variant)),
  new Set(Object.keys(models)),
);
async function bundle(options) {
  const result = await build({
    ...options,
    format: "esm",
    bundle: true,
    write: false,
    minify: true,
  });
  return result.outputFiles[0].text;
}
const html = `<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>RuLive · Fleet study</title>
<style>
body{background:#e2e8ee;color:#192734;font:15px system-ui;overflow:hidden}
header,footer{position:fixed;left:0;right:0;text-align:center;z-index:1}
header{top:5svh} footer{bottom:5svh} p{font-size:13px;font-weight:550;line-height:1.45}
label{display:block;text-transform:uppercase;letter-spacing:2.5px;font-weight:800;font-size:11px;margin-bottom:14px}
button,select{background:white;border:none;padding:12px 18px;border-radius:24px;font:600 15px system-ui;max-width:96vw;color:inherit;box-shadow:0 2px 6px #22335512}
button:hover{background:#172b3d;color:white}
</style>
<body><header><label for="vehicle">RuLive · Exterior study</label><select id="vehicle"></select></header>
<footer><button value="-13,5,-11">Driver</button> <button value="13,5,-11">Doors</button> <button value="-9,19,6">Roof</button> <button value="11,5,13">Rear</button>
<p>Drag to orbit · Pinch or scroll to zoom<br>Illustrative vehicles and route signs · No live data</p></footer>
<script>window.examples=${JSON.stringify(examples)}</script><script type="module">${await bundle({ entryPoints: ["gallery.mjs"] })}</script>
<!--${await readFile("../../node_modules/three/LICENSE", "utf8")}--></body></html>`;
await writeFile(out + "/fleet.html", html);
const browser = await chromium.launch({
  executablePath: process.env.CHROME_PATH,
  args: ["--enable-unsafe-swiftshader"],
});
try {
  const page = await browser.newPage({ viewport: { width: 920, height: 460 } });
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.route(/^https?:/, (r) => {
    errors.push("Unexpected remote request");
    return r.abort();
  });
  await page.goto(new URL(out + "/fleet.html", import.meta.url).href);
  await page.waitForFunction(() => window.preview);
  await page.addScriptTag({
    type: "module",
    content: await bundle({
      stdin: {
        resolveDir: process.cwd(),
        contents: `
      import { GLTFExporter } from "three/addons/exporters/GLTFExporter.js";
      window.binary=async()=>{
        const bytes=await new GLTFExporter().parseAsync(window.preview(),{binary:true});
        return new Promise(resolve=>{const reader=new FileReader();reader.onload=()=>resolve(reader.result.split(",")[1]);reader.readAsDataURL(new Blob([bytes]))});
      };`,
      },
    }),
  });
  const stats = [],
    panels = [];
  for (const [index, example] of examples.entries()) {
    const { title, label, variant, route, side } = example;
    await page.locator("select").selectOption({ index });
    const { metadata, width, bounds, wheels, names } = await page.evaluate(
      () => window.stats,
    );
    assert.equal(metadata.variant, variant);
    assert.equal(metadata.display, route);
    assert.equal(metadata.reference, label);
    assert.equal(width, 1024);
    assert.equal(names.length, 6);
    assert.ok(Math.abs(bounds[0][1]) < 0.001);
    assert.ok(bounds[1][1] >= 3 && bounds[1][1] < 3.9);
    const { L, axles } = profile(variant);
    assert.ok(Math.abs(bounds[1][2] - bounds[0][2] - L) < 0.55);
    for (const [i, wheel] of wheels.entries()) {
      assert.ok(Math.abs(wheel.y) < 0.001);
      assert.ok(Math.abs(wheel.z + L / 2 - axles[i >> 1]) < 0.001);
    }
    const data = Buffer.from(
      await page.evaluate(() => window.binary()),
      "base64",
    );
    const check = await validator.validateBytes(data);
    assert.equal(check.issues.numErrors + check.issues.numWarnings, 0);
    assert.ok(
      data.length < 1024 * 1024 && check.info.totalTriangleCount < 12000,
    );
    await writeFile(out + "/fleet-" + (label || "generic") + ".glb", data);
    stats.push({
      variant,
      label,
      bytes: data.length,
      triangles: check.info.totalTriangleCount,
      height: bounds[1][1],
    });
    if (index < 8)
      panels.push({
        title,
        label,
        image: await page.evaluate((side) => {
          window.view(side * 13, 4.8, -10.3);
          return document.querySelector("canvas").toDataURL();
        }, side),
      });
    await page.getByRole("button", { name: "Roof" }).click();
    assert.ok(
      await page.evaluate(
        () => document.querySelector("canvas").toDataURL().length > 15000,
      ),
    );
  }
  assert.ok(stats[0].height > stats[2].height + 0.2);
  assert.deepEqual(errors, []);
  console.table(stats);
  await writeFile(out + "/fleet.json", JSON.stringify(stats, null, 2) + "\n");
  await page.setViewportSize({ width: 1490, height: 1660 });
  await page.setContent(`<style>
    body{margin:0;background:#e2e8ee;color:#152636;font:500 22px system-ui}header{padding:54px 60px 28px;display:flex;justify-content:space-between;align-items:baseline}
    h1{font-size:43px;letter-spacing:-1.4px;margin:0}main{display:grid;grid-template-columns:1fr 1fr}
    figure{margin:0;display:flex;flex-direction:column;align-items:center}img{height:314px}
    figcaption{font-size:22px;letter-spacing:-.2px;margin-bottom:24px}b{margin-right:12px;color:#b21a35}
    </style><header><h1>RuLive · Fleet study</h1><span>Illustrative exteriors and route assignments</span></header>
    <main>${panels.map(({ title, label, image }) => '<figure><img src="' + image + '"><figcaption><b>#' + label + "</b>" + title + "</figcaption></figure>").join("")}</main>`);
  await page.screenshot({ path: out + "/fleet.png", fullPage: true });
} finally {
  await browser.close();
}
