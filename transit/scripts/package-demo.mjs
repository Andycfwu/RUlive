// Offline source bundle. Only previously committed transit inputs from HEAD.
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { mkdirSync, writeFileSync } from "node:fs";
import assert from "node:assert/strict";
const git = (...args) => execFileSync("git", args, { encoding: "utf8" }).trim();
assert.equal(git("rev-parse", "--show-prefix"), "transit/");
const commit = git("rev-parse", "HEAD");
const root = git("rev-parse", "--show-toplevel");
const single = [
  ".dockerignore",
  "Dockerfile",
  "compose.yaml",
  "deploy/nginx.conf",
  "package.json",
  "package-lock.json",
  "next.config.mjs",
  "tsconfig.json",
  "postcss.config.mjs",
  "tools/axess/model.mjs",
  "tools/axess/paint.mjs",
  ...[
    "load-profile",
    "synthetic-network",
    "probe",
    "monitor",
    "check-stack",
    "demo-origin",
    "import-gtfs",
  ].map((name) => "scripts/" + name + ".mjs"),
];
const files = git(
  "ls-tree",
  "--full-tree",
  "-r",
  "--name-only",
  commit + ":transit",
)
  .split("\n")
  .filter(
    (path) =>
      single.includes(path) ||
      /^(app|api|ingestion|server|core)\/(?:[a-zA-Z0-9-]+\/)*[a-zA-Z0-9.-]+\.(ts|tsx|css|mjs)$/.test(
        path,
      ),
  );
for (const name of single) assert.ok(files.includes(name), "Missing " + name);
const paths = files.map((name) => "transit/" + name);
const staged = git("-C", root, "ls-tree", "-r", commit, "--", ...paths).split(
  "\n",
);
assert.equal(staged.length, files.length);
for (const line of staged) assert.match(line, /^100644 blob /);
const bytes = execFileSync(
  "git",
  ["-C", root, "archive", "--format=tar.gz", commit, "--", ...paths],
  { maxBuffer: 2 * 1024 * 1024 },
);
const digest = createHash("sha256").update(bytes).digest("hex");
const file = "rulive-demo-" + commit.slice(0, 12) + ".tar.gz";
mkdirSync(".preview", { recursive: true });
writeFileSync(".preview/" + file, bytes);
writeFileSync(".preview/" + file + ".sha256", digest + "  " + file + "\n");
console.log(
  JSON.stringify({
    commit,
    file: ".preview/" + file,
    files: files.length,
    bytes: bytes.length,
    sha256: digest,
  }),
);
