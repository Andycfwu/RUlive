import { build } from "esbuild";
import { readFileSync as read, writeFileSync as write, mkdirSync } from "node:fs";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
process.chdir(fileURLToPath(new URL("..", import.meta.url)));
const text = (p) => read(p, "utf8");
const photos = {};
mkdirSync("build", { recursive: true });
for (const key of [
  "Corner",
  "Street",
  "Brick",
  "Patina",
  "CourtWall",
  "Plaza",
  "Tower",
  "Cinema",
  "Shelter",
  "Garden",
  "Overview",
  "Site",
  "CourtB",
  "CourtC",
]) {
  const dest = "build/" + key + ".jpg";
  execFileSync(process.env.PYTHON || "build/env/bin/python", [
    "-c",
    'from PIL import Image;import sys;im=Image.open(sys.argv[1]);im.thumbnail((288,186),Image.Resampling.LANCZOS);im.convert("RGB").save(sys.argv[2],quality=87,optimize=True)',
    "renders/" + key + ".png",
    dest,
  ]);
  photos[key] = "data:image/jpeg;base64," + read(dest).toString("base64");
}
const result = await build({
  entryPoints: ["review/main.js"],
  write: false,
  bundle: true,
  format: "iife",
  minify: true,
  target: "es2021",
  legalComments: "inline",
});
const code =
  "/*\n" +
  text("node_modules/three/LICENSE") +
  "*/\nconst THUMBNAILS=" +
  JSON.stringify(photos) +
  ';const MODEL_DATA="' +
  read("assets/Livingston-Plaza.glb").toString("base64") +
  '";\n' +
  result.outputFiles[0].text;
write(
  "RuLive.html",
  text("review/index.html")
    .replace("/*STYLE*/", () => text("review/style.css"))
    .replace("/*SCRIPT*/", () => code.replaceAll("</script", "<\\/script")),
);
