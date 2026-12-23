const assert=require('node:assert/strict'), fs=require('node:fs')
const current=require('./out/manifest.json'), proof=require('./validation.json')
const A=current.comparison.find(a=>a.lod===2),B=current.assets.find(a=>a.studio)
function walks(row){
 const b=fs.readFileSync('out/'+row.path),i=b.readUInt32LE(12)+20
 const j=JSON.parse(b.subarray(20,i)),t={}
 for(const o of j.nodes.filter(o=>o.name.startsWith('walk_'))){
  assert(!o.matrix&&!o.translation&&!o.rotation&&!o.scale)
  const p=j.meshes[o.mesh].primitives[0]
  const accessor=id=>{
   let a=j.accessors[id],v=j.bufferViews[a.bufferView]
   const T={5126:Float32Array,5125:Uint32Array,5123:Uint16Array,5121:Uint8Array}[a.componentType]
   assert(!v.byteStride)
   return new T(b.buffer,b.byteOffset+i+8+(a.byteOffset||0)+(v.byteOffset||0),a.count*(a.type==='VEC3'?3:1))
  }
  const pos=accessor(p.attributes.POSITION),idx=p.indices===undefined?Array.from({length:pos.length/3},(_,k)=>k):accessor(p.indices)
  t[o.name]=[]
  for(let k=0;k<idx.length;k+=3)t[o.name].push(Array.from(idx.slice(k,k+3),v=>pos.slice(v*3,v*3+3).join(',')).sort().join('/'))
  t[o.name].sort()
 }
 return t
}
const a=walks(A),b=walks(B)
const detail={}
for(const k in a){
 const set=new Set(b[k]);detail[k]=[a[k].length,b[k].length,a[k].filter(t=>!set.has(t)).length]
}
assert.deepEqual(a,b);console.log(detail)
if(!fs.existsSync('contacts.json'))process.exit()
const c=require('./contacts.json'),d=require('../master-busch-realism/contacts.json'),screens=require('./checks.json').result
const sample=Object.values(c.checks).flat().concat(c.loop),prior=Object.values(d.checks).flat().concat(d.loop)
assert.equal(c.hash,proof.hash)
const max=Math.max(...sample.map((s,k)=>Math.abs(s.H-prior[k].H)))
assert(max<.0001);assert(sample.every((s,k)=>s.hit===prior[k].hit))
const verified=[]
for(const pair of [['0','baseline-frontage','pilot-frontage'],['1','before','after'],...[2,15,17,18].map(i=>[''+i,'before-'+i,'after-'+i])]){
 const [before,other,back]=pair.map(key=>screens.find(s=>s.key===key))
 assert.deepEqual(before.position,other.position)
 assert.deepEqual(before.position,back.position)
 assert(other.url.includes('baseline=1')&&back.url.includes('baseline=0')&&other.tri!==before.tri)
 verified.push(before.key)
}
const cold=screens.filter(s=>/^([0-9]+|mobile)$/.test(s.key))
assert.equal(cold.length,21);assert(cold.every(s=>s.wire<15e6))
const result={hash:c.hash,detail,samples:sample.length,maxHeightDelta:max,cameras:verified,coldMax:Math.max(...cold.map(s=>s.wire))}
fs.writeFileSync('comparison.json',JSON.stringify(result,null,2))
console.log(result)
