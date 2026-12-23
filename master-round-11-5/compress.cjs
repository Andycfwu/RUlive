const fs=require('node:fs'),z=require('node:zlib'),crypto=require('node:crypto')
const m=require('./out/manifest.json')
const hash=b=>crypto.createHash('sha256').update(b).digest('hex')
const dir=__dirname+'/cache/br/'
fs.mkdirSync(dir,{recursive:true})
const map={}
const shell=['manifest.json','view.js','search.json','runtime.json','style.css','catalog.js','index.html'].map(path=>{
 const buf=fs.readFileSync(__dirname+'/out/'+path)
 return {path,sha256:hash(buf),bytes:buf.length,shell:true}
})
const top=new Set(['building:4160','collision:621_750','site:621_750:r8-walk'])
for(const a of [...m.assets,...m.comparison,...shell]){
 if(!a.shell&&a.bytes<90000)continue
 const quality=a.shell?10:top.has(a.id)&&a.lod===2?11:6
 const f=dir+a.sha256+'.br'
 let b=fs.existsSync(f)&&(!process.env.REFRESH||quality===6)?fs.readFileSync(f):z.brotliCompressSync(fs.readFileSync(__dirname+'/out/'+a.path),{params:{[z.constants.BROTLI_PARAM_QUALITY]:quality}})
 if(hash(z.brotliDecompressSync(b))!==a.sha256)throw Error(a.path)
 if(fs.existsSync(f)&&fs.statSync(f).size<=b.length)b=fs.readFileSync(f)
 else {
  if(fs.existsSync(f))console.log(a.id,fs.statSync(f).size-b.length,'saved')
  fs.writeFileSync(f+'.tmp',b);fs.renameSync(f+'.tmp',f)
 }
 if(hash(z.brotliDecompressSync(b))!==a.sha256)throw Error(a.path)
 map[a.sha256]=hash(b)
}
fs.writeFileSync(dir+'index.json',JSON.stringify(map))
console.log(Object.keys(map).length,'verified precompressed assets')
