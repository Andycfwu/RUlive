const fs=require('fs'),crypto=require('crypto'),assert=require('assert/strict')
const hash=b=>crypto.createHash('sha256').update(b).digest('hex')
module.exports=()=>{
 const files={}
 fs.mkdirSync('cache/map',{recursive:true})
 function put(name,data){
  const body=JSON.stringify(data)
  fs.writeFileSync('cache/map/'+name,body)
  files[name]=hash(body)
 }
 for(const name of fs.readdirSync('modules/MAP/map')){
  const raw=JSON.parse(fs.readFileSync('modules/MAP/map/'+name))
  const groups={}
  for(const [key,[layers]] of Object.entries(raw.cells)){
   const tile=key.split('_').map(k=>Math.floor(Number(k)/2)).join('_')
   ;(groups[tile]??={})[key]=layers
  }
  const cells={}
  for(const tile of Object.values(groups)){
   const path=hash(JSON.stringify(tile))+'.json'
   put(path,tile)
   for(const key in tile)cells[key]=[path,raw.cells[key][1]]
  }
  const ordered=Object.fromEntries(Object.keys(raw.cells).map(k=>[k,cells[k]]))
  put(name,{...raw,cells:ordered})
  const restored=JSON.parse(fs.readFileSync('cache/map/'+name))
  for(const [key,v] of Object.entries(restored.cells))v[0]=JSON.parse(fs.readFileSync('cache/map/'+v[0]))[key]
  assert.deepEqual(restored,raw)
 }
 return files
}
