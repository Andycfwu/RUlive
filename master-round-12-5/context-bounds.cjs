// The repeated datum plane spans the entire district. Cull the remaining
// contents by the union of their transformed mesh bounds instead.
const fs=require('fs'),T=require('../master-round-5/node_modules/three')
module.exports=m=>{
 const out={}
 for(const a of m.assets.filter(a=>a.role==='context'&&a.source==='R8')){
  const b=fs.readFileSync('../master-round-11-5/out/'+a.path)
  const j=JSON.parse(b.subarray(20,20+b.readUInt32LE(12))),box=new T.Box3()
  function visit(i,parent){
   const n=j.nodes[i],local=new T.Matrix4()
   if(n.matrix)local.fromArray(n.matrix)
   else local.compose(new T.Vector3(...(n.translation||[0,0,0])),new T.Quaternion(...(n.rotation||[0,0,0,1])),new T.Vector3(...(n.scale||[1,1,1])))
   const mat=parent.clone().multiply(local)
   for(const k of n.children||[])visit(k,mat)
   const mesh=j.meshes[n.mesh]
   if(!mesh||/Terrain . Datum/.test(mesh.name))return
   for(const p of mesh.primitives){
    const v=j.accessors[p.attributes.POSITION]
    box.union(new T.Box3(new T.Vector3(...v.min),new T.Vector3(...v.max)).applyMatrix4(mat))
   }
  }
  for(const k of j.scenes[j.scene||0].nodes)visit(k,new T.Matrix4())
  if(!box.isEmpty())out[a.id]=[155235+box.min.x,187849-box.max.z,155235+box.max.x,187849-box.min.z]
 }
 fs.writeFileSync('engine/context-bounds.json',JSON.stringify(out))
}
