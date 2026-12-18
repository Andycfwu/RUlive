const fs = require("fs"),
  v = require("../../../../master-round-3/node_modules/gltf-validator");
(async () => {
  const result = {};
  for (const f of [
    "model.glb",
    ...fs
      .readdirSync("studies")
      .filter((f) => f.endsWith(".glb"))
      .map((f) => "studies/" + f),
  ]) {
    let r = await v.validateBytes(new Uint8Array(fs.readFileSync(f)), {
      writeTimestamp: false,
    });
    result[f] = r;
    console.log(
      f,
      r.issues.numErrors,
      r.issues.numWarnings,
      r.issues.numInfos,
      r.info.totalTriangleCount,
      r.issues.messages.slice(0, 1),
    );
    if (r.issues.numErrors || r.issues.numWarnings) process.exitCode = 1;
  }
  fs.writeFileSync("validator.json", JSON.stringify(result, null, 2));
})();
