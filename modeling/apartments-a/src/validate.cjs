const validate = require('../.work/node_modules/gltf-validator')
validate.validateBytes(new Uint8Array(require('fs').readFileSync('candidate/model.glb')),{maxIssues:10000}).then(({issues})=>{
 console.log('Khronos errors, warnings, info',issues.numErrors,issues.numWarnings,issues.numInfos)
 console.log([...new Set(issues.messages.map(x=>x.code))])
 if(issues.numErrors || issues.numWarnings)process.exitCode=1
})
