import { readFileSync as read, writeFileSync as write } from "node:fs";
import { createHash } from "node:crypto";
import assert from "node:assert/strict";
import validator from "../.work/node_modules/gltf-validator/index.js";
const paths = ["candidate-01/model.glb", process.argv[2] || "model.glb"];
const report = {};
for (const path of paths) {
  const bytes = read(path);
  const { issues, info, validatorVersion } = await validator.validateBytes(new Uint8Array(bytes), {
    maxIssues: 0,
  });
  const counts = {};
  for (const { code } of issues.messages) counts[code] = (counts[code] || 0) + 1;
  report[path] = {
    validatorVersion,
    sha256: createHash("sha256").update(bytes).digest("hex"),
    bytes: bytes.length,
    triangles: info.totalTriangleCount,
    counts,
    issues,
  };
  console.log(path, validatorVersion, bytes.length, info.totalTriangleCount, counts);
}
if (paths[1] === "model.glb") {
  write("validation.json", JSON.stringify(report, null, 2) + "\n");
  const last = report["model.glb"].issues;
  assert.equal(last.numErrors + last.numWarnings, 0);
}
