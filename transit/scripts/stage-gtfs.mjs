// Validate in isolation. Deployment promotion is a separate, reversible operation.
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import {
  mkdtemp,
  mkdir,
  readFile,
  writeFile,
  rename,
  rm,
  stat,
  copyFile,
} from "node:fs/promises";
import { resolve, join } from "node:path";
import { limitedBytes } from "../core/limited.ts";
import { eastern } from "../core/campusTime.ts";
import { seasonal } from "../core/season.ts";
const root = resolve(".gtfs");
const source = process.argv[2] || join(root, "source.zip");
const max = 32 * 1024 * 1024;
await mkdir(root, { recursive: true });
const tmp = await mkdtemp(join(root, "check-"));
try {
  const archive = join(tmp, "source.zip");
  if (source === "--download") {
    if (process.env.TRANSIT_ALLOW_DOWNLOAD !== "yes")
      throw Error("Feed download disabled");
    const res = await fetch("https://rutgers.tripshot.com/v1/gtfs.zip", {
      signal: AbortSignal.timeout(45000),
      redirect: "error",
    });
    if (!res.ok) throw Error("GTFS HTTP " + res.status);
    await writeFile(archive, await limitedBytes(res, max));
  } else {
    if ((await stat(source)).size > max) throw Error("Archive too large");
    await copyFile(source, archive);
  }
  await mkdir(join(tmp, "app"));
  execFileSync(
    process.execPath,
    [resolve("scripts/import-gtfs.mjs"), archive],
    { cwd: tmp, timeout: 90000, stdio: "inherit" },
  );
  const network = JSON.parse(
    await readFile(join(tmp, "app/gtfs.json"), "utf8"),
  );
  const hash = createHash("sha256")
    .update(await readFile(archive))
    .digest("hex");
  if (hash !== network.sha256) throw Error("Digest mismatch");
  const today = eastern(Date.now() / 1000).day;
  const lastDay = Math.max(
    ...network.network.map(
      ({ calendar: c }) => c.start + c.slots.findLastIndex((slot) => slot >= 0),
    ),
  );
  if (lastDay < today) throw Error("No remaining calendar coverage");
  const candidate = join(root, "candidate.zip");
  await rename(archive, candidate);
  console.log(
    JSON.stringify({
      candidate,
      sha256: hash,
      seasonalRoutes: network.network
        .filter((r) => seasonal(r.id))
        .map((r) => r.id),
      scheduledToday: network.network
        .filter(({ calendar: c }) => c.slots[today - c.start] >= 0)
        .map((r) => r.id),
      lastServiceDay: new Date(lastDay * 86400000).toISOString().slice(0, 10),
    }),
  );
} finally {
  await rm(tmp, { recursive: true });
}
