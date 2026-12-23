const fs=require('fs'),assert=require('assert'),sha=b=>require('crypto').createHash('sha256').update(b).digest('hex'),check=require('../master-round-5/node_modules/gltf-validator')
;(async()=>{
const url='http://127.0.0.1:4313/',raw=fs.readFileSync('out/manifest.json'),hash=sha(raw)
assert.equal(sha(Buffer.from(await(await fetch(url+'manifest.json')).arrayBuffer())),hash)
const m=JSON.parse(raw),old=require('../master-busch-realism/out/manifest.json')
const report={hash,assets:0,glb:[]}
assert.deepStrictEqual(old.assets.filter(a=>a.id!=='building:3834'),m.assets.filter(a=>a.id!=='building:3834'))
assert.deepStrictEqual(m.comparison,old.assets.filter(a=>a.id==='building:3834'))
for(const [f,d] of Object.entries(m.files))assert.equal(sha(fs.readFileSync('out/'+f)),d)
for(const a of [...m.assets,...m.comparison]){
 const b=fs.readFileSync('out/'+a.path);assert.equal(sha(b),a.sha256);assert.equal(b.length,a.bytes);report.assets++
 if(a.source.startsWith('BSC')){
 const r=await fetch(url+a.path);assert.equal(r.headers.get('x-rulive-manifest'),hash)
 assert.equal(sha(Buffer.from(await r.arrayBuffer())),a.sha256)
 const {issues,info}=await check.validateBytes(b)
 report.glb.push({lod:a.lod,bytes:b.length,errors:issues.numErrors,warnings:issues.numWarnings,info:issues.numInfos,triangles:info.totalTriangleCount})
 assert.equal(issues.numErrors+issues.numWarnings,0)
 }
}
console.log(report)
fs.writeFileSync('validation.json',JSON.stringify(report,null,2))
})()
