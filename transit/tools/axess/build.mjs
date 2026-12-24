import { build } from "esbuild";
import { chromium } from "playwright";
import validator from "gltf-validator";
import { writeFile, mkdir, readFile } from "node:fs/promises";
import assert from "node:assert/strict";
import { fileURLToPath } from "node:url";
process.chdir(fileURLToPath(new URL(".", import.meta.url)));
const out = "../../.preview/axess";
await mkdir(out, { recursive: true });
const bundle = async (options) =>
  (await build({ ...options, format: "esm", bundle: true, write: false }))
    .outputFiles[0].text;
const browser = await chromium.launch({
  executablePath: process.env.CHROME_PATH,
  args: ["--enable-unsafe-swiftshader"],
});
try {
  const page = await browser.newPage({
    viewport: { width: 1440, height: 850 },
  });
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.route(/^https?:/, (request) => {
    errors.push("Unexpected remote request");
    return request.abort();
  });
  await page.addScriptTag({
    type: "module",
    content: await bundle({
      stdin: {
        resolveDir: process.cwd(),
        contents: `
import {axess} from './model.mjs';
import {GLTFExporter} from 'three/addons/exporters/GLTFExporter.js';
window.make=async(number,route,compact)=>{
 const bytes=await new GLTFExporter().parseAsync(axess(number,route,compact),{binary:true});
 return new Promise(resolve=>{const reader=new FileReader();reader.onload=()=>resolve(reader.result.split(',')[1]);reader.readAsDataURL(new Blob([bytes]))})
}`,
      },
    }),
  });
  const number = process.argv[2] || "2742",
    route = process.argv[3] || "LX";
  assert.match(number, /^\d{4,5}E?$/);
  assert.match(route, /^[A-Z0-9 ]{1,10}$/);
  const compact = process.argv[4] === "compact";
  const raw = await page.evaluate(
    (args) => window.make(...args),
    [number, route, compact],
  );
  const data = Buffer.from(raw, "base64");
  const check = await validator.validateBytes(data);
  console.log(
    check.issues.messages.slice(0, 4),
    check.info.totalTriangleCount,
    data.length,
  );
  assert.equal(check.issues.numErrors, 0);
  assert.equal(check.issues.numWarnings, 0);
  assert.ok(data.length < 1024 * 1024 && check.info.totalTriangleCount < 12000);
  const name =
    "axess-" +
    number +
    "-" +
    route.replaceAll(" ", "-") +
    (compact ? "-compact" : "");
  const html =
    '<!doctype html><meta name="viewport" content="width=device-width, initial-scale=1"><title>RuLive · ' +
    number +
    " · " +
    route +
    ' design preview</title><body><script>window.asset="' +
    raw +
    '"</script><script type="module">' +
    (await bundle({ entryPoints: ["studio.mjs"], minify: true })) +
    "</script>";
  const license = await readFile("../../node_modules/three/LICENSE", "utf8");
  await writeFile(out + "/" + name + ".html", html + "<!--" + license + "-->");
  await page.goto(new URL(out + "/" + name + ".html", import.meta.url).href);
  await page.waitForFunction(() => window.stats);
  const { bounds, names, metadata, wheels, width } = await page.evaluate(
    () => window.stats,
  );
  console.log(bounds, names);
  assert.ok(Math.abs(bounds[0][1]) < 0.001);
  assert.deepEqual(names, [
    "Coachwork",
    "Fittings",
    "FrontRight",
    "FrontLeft",
    "RearRight",
    "RearLeft",
  ]);
  assert.equal(metadata.display, route);
  assert.equal(metadata.reference, number);
  assert.equal(width, compact ? 1024 : 2048);
  for (const w of wheels) assert.ok(Math.abs(w.y) < 0.001);
  assert.ok(Math.abs(wheels[2].z - wheels[0].z - 275 * 0.0254) < 0.001);
  await writeFile(out + "/" + name + ".glb", data);
  for (const [key, angles] of Object.entries({
    driver: [-12, 5, -13],
    doors: [13, 4, -12],
    map: [-12, 17, 7],
    rear: [8, 5, 14],
  })) {
    await page.evaluate((a) => window.view(...a), angles);
    await page.screenshot({
      path: out + "/" + (compact ? "compact-" : "") + key + ".png",
    });
  }
  await page.setViewportSize({ width: 390, height: 844 });
  await page.waitForFunction(
    () => document.querySelector("canvas").width === 390,
  );
  const before = await page.screenshot();
  await page.mouse.move(120, 425);
  await page.mouse.down();
  await page.mouse.move(250, 430, { steps: 5 });
  await page.mouse.up();
  assert.ok(
    !before.equals(await page.screenshot()),
    "Orbit did not change the preview",
  );
  assert.deepEqual(errors, []);
} finally {
  await browser.close();
}
