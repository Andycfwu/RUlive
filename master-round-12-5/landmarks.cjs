// Bake world transforms, texture averages and vertex colors into a single
// untextured mesh. These are visual stand-ins only, never collision data.
const fs=require('fs'),z=require('zlib'),hash=b=>require('crypto').createHash('sha256').update(b).digest('hex')
const T=require('../master-round-5/node_modules/three'),sharp=require('../master-round-5/node_modules/sharp')
const lower=v=>v<=.04045?v/12.92:Math.pow((v+.055)/1.055,2.4)
async function bake(a){
 const b=fs.readFileSync('../master-round-11-5/out/'+a.path)
 if(hash(b)!==a.sha256)throw Error('Source mismatch')
 const n=b.readUInt32LE(12),g=JSON.parse(b.subarray(20,20+n)),bin=b.subarray(28+n)
 const view=i=>{const v=g.bufferViews[i];return bin.subarray(v.byteOffset||0,(v.byteOffset||0)+v.byteLength)}
 const palette=await Promise.all(g.materials.map(async m=>{
  const p=m.pbrMetallicRoughness||{},c=(p.baseColorFactor||[1,1,1]).slice(0,3)
  if(p.baseColorTexture){
   const image=g.images[g.textures[p.baseColorTexture.index].source]
   const rgb=await sharp(view(image.bufferView)).resize(1,1).toColourspace('srgb').removeAlpha().raw().toBuffer()
   for(let j=0;j<3;j++)c[j]*=lower(rgb[j]/255)
  }
  return c
 }))
 function attr(i){
  const t=g.accessors[i],v=g.bufferViews[t.bufferView],k={VEC3:3,VEC4:4,SCALAR:1}[t.type]
  const C={5126:Float32Array,5125:Uint32Array,5123:Uint16Array,5121:Uint8Array}[t.componentType]
  if(!k||!C||t.sparse||v.byteStride&&v.byteStride!==C.BYTES_PER_ELEMENT*k)throw Error('Unexpected layout '+a.id)
  return new T.BufferAttribute(new C(bin.buffer,bin.byteOffset+(v.byteOffset||0)+(t.byteOffset||0),t.count*k),k,!!t.normalized)
 }
 const xyz=[],rgb=[],indices=[],unique=new Map(),box=new T.Box3(),u=new T.Vector3(),v=new T.Vector3()
 let total=0
 function node(i,parent){
  const item=g.nodes[i],local=new T.Matrix4()
  if(item.matrix)local.fromArray(item.matrix)
  else local.compose(new T.Vector3(...(item.translation||[0,0,0])),new T.Quaternion(...(item.rotation||[0,0,0,1])),new T.Vector3(...(item.scale||[1,1,1])))
  const world=parent.clone().multiply(local)
  for(const j of item.children||[])node(j,world)
  if(item.mesh==null)return
  const site=a.source==='BSC'&&/^(walk_|surface_|Planting|Outer foliage|bark|shadeleaf)/i.test(item.name)
  for(const p of g.meshes[item.mesh].primitives){
   const pos=attr(p.attributes.POSITION),colors=p.attributes.COLOR_0==null?null:attr(p.attributes.COLOR_0)
   const idx=p.indices==null?null:attr(p.indices).array,count=idx?.length??pos.count
   total+=count/3
   if(site)continue
   const signage=/Type$|Letters|Signage|Lettering/i.test(g.materials[p.material]?.name)
   const tint=palette[p.material]||[1,1,1]
   const points=Array.from({length:pos.count},(_,j)=>new T.Vector3().fromBufferAttribute(pos,j).applyMatrix4(world).multiplyScalar(100).round().multiplyScalar(.01))
   function index(j){
    const pt=points[j],c=colors?new T.Vector3().fromBufferAttribute(colors,j).toArray():[1,1,1]
    const color=tint.map((value,k)=>Math.min(255,Math.round(value*c[k]*255)))
    const key=[pt.x,pt.y,pt.z,...color].join(',')
    if(!unique.has(key)){unique.set(key,xyz.length/3);box.expandByPoint(pt);xyz.push(pt.x,pt.y,pt.z);rgb.push(...color,255)}
    return unique.get(key)
   }
   for(let j=0;j<count;j+=3){
    const x=idx?idx[j]:j,y=idx?idx[j+1]:j+1,k=idx?idx[j+2]:j+2
    u.subVectors(points[y],points[x]);v.subVectors(points[k],points[x])
    const span=Math.max(u.lengthSq(),v.lengthSq(),points[y].distanceToSquared(points[k]))
    const area=u.cross(v).length()*.5
    if(area===0||!signage&&(area<.006||area<.075&&span<2.25))continue
    indices.push(index(x),index(y),index(k))
   }
  }
 }
 for(const i of g.scenes[g.scene||0].nodes)node(i,new T.Matrix4())
 if(!indices.length||!xyz.every(Number.isFinite)||!rgb.every(Number.isFinite))throw Error('Empty or invalid preview '+a.id)
 const small=xyz.length/3<65536
 const payload=[new Float32Array(xyz),new Uint8Array(rgb),small?new Uint16Array(indices):new Uint32Array(indices)]
 let bytes=0
 const bufferViews=payload.map((x,i)=>{const v={buffer:0,byteOffset:bytes,byteLength:x.byteLength,target:i===2?34963:34962};bytes+=x.byteLength;return v})
 const gltf={asset:{version:'2.0',generator:'RuLive distance mesh'},scene:0,scenes:[{nodes:[0]}],nodes:[{mesh:0,name:a.id+' exterior'}],
  materials:[{name:'Facade',doubleSided:true,pbrMetallicRoughness:{metallicFactor:0,roughnessFactor:.91}}],
  meshes:[{primitives:[{attributes:{POSITION:0,COLOR_0:1},indices:2,material:0}]}],buffers:[{byteLength:bytes}],bufferViews,
  accessors:[{bufferView:0,componentType:5126,type:'VEC3',count:xyz.length/3,min:box.min.toArray(),max:box.max.toArray()},
   {bufferView:1,componentType:5121,type:'VEC4',normalized:true,count:rgb.length/4},{bufferView:2,componentType:small?5123:5125,type:'SCALAR',count:indices.length}]}
 const json=Buffer.from(JSON.stringify(gltf)),jl=Math.ceil(json.length/4)*4,bl=Math.ceil(bytes/4)*4
 const out=Buffer.alloc(28+jl+bl)
 out.write('glTF');out.writeUInt32LE(2,4);out.writeUInt32LE(out.length,8);out.writeUInt32LE(jl,12);out.write('JSON',16)
 out.fill(32,20,20+jl);json.copy(out,20);out.writeUInt32LE(bl,20+jl);out.write('BIN',24+jl)
 payload.forEach((x,i)=>Buffer.from(x.buffer).copy(out,28+jl+bufferViews[i].byteOffset))
 const sha256=hash(out)
 fs.writeFileSync('cache/'+sha256+'.glb',out)
 const gzip=z.gzipSync(out,{level:5}).length
 return {sourceHash:a.sha256,sha256,path:'assets/'+sha256+'.glb',bytes:out.length,triangles:indices.length/3,total,gzip}
}
module.exports=async m=>{
 const rows={}
 for(const a of m.assets.filter(a=>a.lod===2&&((a.kind==='building'&&a.id!=='building:4180')||a.role==='bridge'))){
  rows[a.id]=await bake(a)
 }
 fs.writeFileSync('engine/landmarks.json',JSON.stringify(rows,null,2))
 return rows
}
if(require.main===module)module.exports(require('../master-round-11-5/out/manifest.json')).then(r=>{for(const [id,v] of Object.entries(r))console.log(id,v.triangles,v.total,v.gzip)})
