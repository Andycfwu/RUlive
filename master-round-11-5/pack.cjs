// Local web delivery only. Compress opaque surface maps at their original resolution.
// Keep each bufferView index and verify every non-image byte after encoding.
const fs=require('fs'), assert=require('assert'), crypto=require('crypto'), {execFileSync}=require('child_process')
const hash=b=>crypto.createHash('sha256').update(b).digest('hex')
const base=process.argv[2],b=fs.readFileSync('out/assets/'+base+'.glb')
assert.equal(hash(b),base)
const parse=b=>{
 const end=b.readUInt32LE(12)+20,m=JSON.parse(b.subarray(20,end))
 return {m,views:m.bufferViews.map(v=>b.subarray(end+8+v.byteOffset,end+8+v.byteOffset+v.byteLength))}
}
const {m,views}=parse(b),parts=[],images=new Set(),report=[]
assert(m.materials.every(x=>!x.alphaMode||x.alphaMode==='OPAQUE'))
let len=0
for(const a of m.images){
 if(a.mimeType!=='image/png')continue
 const bytes=views[a.bufferView]
 assert(bytes[25]===2&&!bytes.includes(Buffer.from('tRNS')))
 const name='cache/'+hash(bytes)
 if(!fs.existsSync(name+'.jpg')){
  fs.writeFileSync(name+'.png',bytes)
  execFileSync('/usr/bin/sips',['-s','format','jpeg','-s','formatOptions','88',name+'.png','--out',name+'.jpg'])
  fs.unlinkSync(name+'.png')
 }
 const jpg=fs.readFileSync(name+'.jpg')
 images.add(a.bufferView);a.mimeType='image/jpeg'
 report.push({name:a.name,bytes:bytes.length,encoded:jpg.length})
 views[a.bufferView]=jpg
}
for(const [i,v] of m.bufferViews.entries()){
 const blob=views[i], pad=Buffer.alloc((-blob.length)&3)
 v.byteLength=blob.length;v.byteOffset=len
 parts.push(blob,pad);len+=blob.length+pad.length
}
m.buffers[0].byteLength=len
const json=Buffer.from(JSON.stringify(m)),j=Buffer.concat([json,Buffer.alloc((-json.length)&3,32)])
const header=Buffer.from(b.subarray(0,20)),bin=Buffer.alloc(8)
header.writeUInt32LE(28+j.length+len,8);header.writeUInt32LE(j.length,12)
bin.writeUInt32LE(len);bin.write('BIN\0',4)
const out=Buffer.concat([header,j,bin,...parts]),result=parse(out),original=parse(b)
result.views.forEach((v,i)=>{if(!images.has(i))assert(v.equals(original.views[i]))})
for(const k in m)if(!['buffers','bufferViews','images'].includes(k))assert.deepStrictEqual(result.m[k],original.m[k])
const sha=hash(out)
fs.writeFileSync('out/assets/'+sha+'.glb',out)
fs.writeFileSync('proof/walk.json',JSON.stringify({base,sha,unchangedViews:views.length-images.size,report},null,2))
console.log(sha)
