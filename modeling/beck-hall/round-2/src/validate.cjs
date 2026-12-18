const fs=require("node:fs")
const validate=require("../../../../master-round-5/node_modules/gltf-validator")
;(async()=>{for(const name of ["model.glb","previews/NotchStudy.glb","previews/StudyGround.glb"]){
const r=await validate.validateBytes(new Uint8Array(fs.readFileSync(name)))
const {numErrors,numWarnings,numInfos,messages}=r.issues
console.log(name,r.validatorVersion,numErrors,"errors",numWarnings,"warnings",numInfos,"info")
if(messages.length)console.log(messages.slice(0,4))
if(numErrors||numWarnings)process.exitCode=1
}})()
