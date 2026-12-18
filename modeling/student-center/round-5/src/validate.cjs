const fs=require('fs')
;(async()=>{
for(const p of ['model','studies/openings']){
 const v=await require('../../../../master-round-4-lsc/node_modules/gltf-validator').validateBytes(fs.readFileSync(p+'.glb'))
 fs.writeFileSync(p=='model'?'validation.json':'studies/validation.json',JSON.stringify(v,null,2))
 const {numErrors,numWarnings,numInfos,numHints}=v.issues
 console.log(p,numErrors,numWarnings,numInfos,numHints,v.info.totalTriangleCount)
 if(numErrors||numWarnings)process.exitCode=1
}
})()
