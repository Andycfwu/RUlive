const fs=require('fs')
require('../../../../master-round-4/node_modules/gltf-validator').validateBytes(fs.readFileSync('model.glb')).then(r=>{
 fs.writeFileSync('validation.json',JSON.stringify(r,null,2))
 console.log(r.issues.numErrors,r.issues.numWarnings)
 if(r.issues.numErrors || r.issues.numWarnings) process.exitCode=1
})
