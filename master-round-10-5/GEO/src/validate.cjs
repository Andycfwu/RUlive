const fs=require('node:fs'), path=require('node:path')
const validator=require('../../../master-round-5/node_modules/gltf-validator')
const root=path.resolve(__dirname,'..')
const records=JSON.parse(fs.readFileSync(path.join(root,'out/assets.json')))
;(async()=>{
  const results=[]
  for (const row of records) {
    const bytes=fs.readFileSync(path.join(root,'out',row.path))
    const r=await validator.validateBytes(new Uint8Array(bytes),{uri:row.path,maxIssues:4})
    results.push({name:row.path,version:r.validatorVersion,hash:row.sha256,...r.issues})
  }
  fs.writeFileSync(path.join(root,'checks/validator.json'),JSON.stringify(results))
  const bad=results.filter(r=>r.numWarnings||r.numErrors)
  console.log('Checked',results.length,'with issues',bad.length,bad.slice(0,1))
  if(bad.length)process.exitCode=1
})().catch(e=>{console.error(e);process.exitCode=1})
