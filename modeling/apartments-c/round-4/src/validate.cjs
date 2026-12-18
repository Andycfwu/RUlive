const fs = require("fs"),
  v = require("../../../../master-round-3/node_modules/gltf-validator");
v.validateBytes(new Uint8Array(fs.readFileSync("model.glb")), {
  writeTimestamp: false,
}).then((r) => {
  fs.writeFileSync("validator.json", JSON.stringify(r, null, 2));
  console.log(
    r.issues.numErrors,
    r.issues.numWarnings,
    r.issues.messages.slice(0, 2),
    r.info,
  );
});
