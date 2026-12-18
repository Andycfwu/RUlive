const fs=require('fs'),assert=require('node:assert/strict')
;(async()=>{
 for(const file of process.argv.slice(2)){
 const v=await require('../../../../master-round-5/node_modules/gltf-validator').validateBytes(fs.readFileSync(file))
 fs.writeFileSync(file.replace(/[^/]+[.]glb$/,'validation.json'),JSON.stringify(v,null,2))
 const {numErrors,numWarnings,numInfos,numHints}=v.issues
 console.log(file,fs.statSync(file).size,numErrors,numWarnings,numInfos,numHints,v.info.totalTriangleCount)
 assert(!numErrors&&!numWarnings)
 }
})()
