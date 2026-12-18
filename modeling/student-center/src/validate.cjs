const fs=require('fs')
require('../.work/node_modules/gltf-validator').validateBytes(fs.readFileSync('model.glb')).then(r=>{
 fs.writeFileSync('validation.json',JSON.stringify(r,null,2))
 console.log(r.issues.numErrors,r.issues.numWarnings)
})
