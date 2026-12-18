import { build } from "esbuild";
import { readFileSync as read, writeFileSync as write, mkdirSync } from "node:fs";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
process.chdir(fileURLToPath(new URL("..", import.meta.url)));
const text = (p) => read(p, "utf8");
const photos = {};
mkdirSync("build", { recursive: true });
for (const key of [
  "Crossing","Balcony","Bend","ParkingB", "InnerB", "OuterB", "LinkB", "Market", "GardenC",
  "FrontC", "Apron", "WalkA", "Entrance", "Forecourt", "Campus", "Center", "Corner",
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
  execFileSync(process.env.PYTHON || "../phase-2/build/env/bin/python", [
    "-c",
    'from PIL import Image;import sys;im=Image.open(sys.argv[1]);im=im.crop((round(im.width*.08),round(im.height*.14),round(im.width*.92),round(im.height*.79)));im.thumbnail((288,186),Image.Resampling.LANCZOS);im.convert("RGB").save(sys.argv[2],quality=87,optimize=True)',
    (["Crossing","Balcony","Bend","Entrance","Center","Forecourt"].includes(key) ? "previews/" : ["ParkingB","InnerB","OuterB","LinkB"].includes(key) ? "../master-round-4/previews/" : "../master-round-3/previews/") + key + ".png",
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
  ';const GIS_DATA="' + read("assets/footprints.glb").toString("base64") + '"' +
  ';const MODEL_DATA="' +
  read("assets/RuLive-Master.glb").toString("base64") +
  '";\n' +
  result.outputFiles[0].text;
write(
  "RuLive.html",
  text("review/index.html")
    .replace("/*STYLE*/", () => text("review/style.css"))
    .replace("/*SCRIPT*/", () => code.replaceAll("</script", "<\\/script")),
);
