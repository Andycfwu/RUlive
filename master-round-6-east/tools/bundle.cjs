const path=require('path'),fs=require('fs')
process.chdir(path.join(__dirname,'..'))
const mod=path.resolve('../master-round-5/node_modules')
const dep=k=>require(mod+'/'+k)
const read=file=>fs.readFileSync(file,'utf8')
;(async()=>{
 const io=new (dep('@gltf-transform/core').NodeIO)().registerExtensions(dep('@gltf-transform/extensions').ALL_EXTENSIONS)
 const doc=await io.read('../master-round-6-fit/assets/Livingston-fit.glb')
 for (const n of doc.getRoot().listScenes()[0].listChildren())
 if(!n.getName().startsWith('Terrain / Fit ')&&!['Terrain / South Lawns','Terrain / South Walkways'].includes(n.getName()))n.dispose()
 await doc.transform(dep('@gltf-transform/functions').prune())
 const old=Buffer.from(await io.writeBinary(doc))
 const js=dep('esbuild').buildSync({entryPoints:['tools/view.js'],bundle:true,minify:true,write:false,nodePaths:[mod],target:'es2021',legalComments:'inline'})
 const checks=JSON.parse(read('assets/drafts.json')).hashes
 const drafts=['carr.glb','lucy.glb'].map(f=>{
  const bytes=fs.readFileSync('build/'+f)
  if(require('crypto').createHash('sha256').update(bytes).digest('hex')!==checks[f])throw Error('Retest '+f)
  return bytes.toString('base64')
 })
 const code='/*'+read(mod+'/three/LICENSE')+'*/\nconst DRAFTS='+JSON.stringify(drafts)+',OUTLINES='+read('build/outlines.json')+',CAMS='+read('../modeling/round-6/follow-up/cameras.json')+',OLD="'+old.toString('base64')+'",NEW="'+fs.readFileSync('assets/Livingston-fit.glb').toString('base64')+'";\n'+js.outputFiles[0].text
 fs.writeFileSync('Livingston.html',read('tools/template.html').replace('/*BUNDLE*/',()=>code))
})().catch(e=>{console.error(e.message.slice(0,350));process.exitCode=1})
