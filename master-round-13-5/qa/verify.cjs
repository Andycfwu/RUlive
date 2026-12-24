const fs=require('fs'),crypto=require('crypto'),V=require('../../master-round-5/node_modules/gltf-validator')
const variants=require('../proof/variants.json'),pending=Object.keys(variants),report={checked:0,total:pending.length,issues:[]}
async function work(){
 while(pending.length){
 const h=pending.pop(),r=await fetch('http://127.0.0.1:4335/assets/'+h+'.glb'),b=Buffer.from(await r.arrayBuffer())
 if(!r.ok||crypto.createHash('sha256').update(b).digest('hex')!==h)throw Error(h)
 const {issues}=await V.validateBytes(b,{maxIssues:4})
 if(issues.numErrors||issues.numWarnings)report.issues.push({h,issues})
 report.checked++
 }
}
Promise.all(Array.from({length:4},work)).then(()=>{fs.writeFileSync('proof/glbs.json',JSON.stringify(report));console.log(report.checked,report.issues.length,report.issues[0]?.issues?.messages?.[0])})
