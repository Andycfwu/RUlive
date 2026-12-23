const fs=require('node:fs'),path=require('node:path'),M=path.resolve(__dirname,'../..'),deps=M+'/master-round-5/node_modules'
const out=path.resolve(__dirname,'../cache')
function put(n,b){const f=out+'/'+n;fs.writeFileSync(f+'.tmp',b);fs.renameSync(f+'.tmp',f)}
for(const f of ['style.css','index.html'])put(f,fs.readFileSync(__dirname+'/'+f))
for(const f of ['catalog.js','view.js'])put(f,require(deps+'/esbuild').buildSync({entryPoints:[__dirname+'/'+f],nodePaths:[deps],write:false,target:'es2021',minify:true,bundle:true,legalComments:'inline'}).outputFiles[0].contents)
