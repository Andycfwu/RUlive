// Isolate the one reviewed archive from all other local data and credentials.
import { createHash } from "node:crypto";
import { execFileSync } from "node:child_process";
import { mkdir, readFile, writeFile, rm, rmdir } from "node:fs/promises";
const zip = await readFile(".gtfs/candidate.zip");
const digest = createHash("sha256").update(zip).digest("hex");
if (digest !== process.env.GTFS_SHA256)
  throw Error("Review and set GTFS_SHA256 first");
const retrieved = new Date(process.env.GTFS_RETRIEVED).toISOString();
const dir = ".gtfs/reviewed";
await mkdir(dir, { mode: 0o700 });
try {
  await writeFile(dir + "/candidate.zip", zip, { mode: 0o600, flag: "wx" });
  execFileSync(
    "docker",
    [
      "compose",
      "-f",
      "compose.yaml",
      "-f",
      "compose.live.yaml",
      "build",
      "web",
    ],
    { stdio: "inherit", env: { ...process.env, GTFS_RETRIEVED: retrieved } },
  );
} finally {
  await rm(dir + "/candidate.zip", { force: true });
  await rmdir(dir);
}
