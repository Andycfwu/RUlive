const fs=require('fs'),validator=require('../../../apartments-b/.work/node_modules/gltf-validator')
validator.validateBytes(new Uint8Array(fs.readFileSync('model.glb')),{uri:'model.glb',maxIssues:10000}).then(r=>{
 fs.writeFileSync('validator.json',JSON.stringify(r,null,2)+'\n')
 console.log(r.validatorVersion,r.issues.numErrors,r.issues.numWarnings,r.issues.numInfos,r.issues.numHints,r.issues.messages.slice(0,2))
 if(r.issues.numErrors||r.issues.numWarnings)process.exitCode=1
})
