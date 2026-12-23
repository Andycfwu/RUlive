// Apply the exact cut list on the live parent only. Three raycasts and drawing
// use the same index and drawRange. Restore it before leaving the near area.
export function syncLayers(live) {
 const cuts=new Map(),bindings=[]
 for(const owner of ['GEO','KIT'])for(const v of live.values()){
  const {row,root}=v
  if(row.source!==owner||!row.qa?.requires)continue
  root.visible=Object.entries(row.qa.requires).every(([id,h])=>{
   const mate=live.get(id)
   return mate?.row.sha256===h && mate.root.visible
  })
  if(!root.visible)continue
  for(const cut of row.qa.cuts||[]){
   if(cuts.has(cut.id))throw Error('overlapping cut '+cut.id)
   cuts.set(cut.id,cut)
  }
  bindings.push(...row.qa.collisions)
 }
 for(const v of live.values()){
  const cut=cuts.get(v.row.id)
  if(v.cut?.spec===cut)continue
  if(v.cut){
   const {g,copy}=v.cut
   g.index.array.set(copy);g.index.needsUpdate=true;g.setDrawRange(0,copy.length);delete v.cut
  }
  if(!cut)continue
  const g=v.floors[0].geometry,a=g.index.array
  if(v.floors.length!==1||a.length!==cut.n*3)throw Error('stale ground '+v.row.id)
  const copy=a.slice()
  let pos=0,last=0
  for(const [u,n] of cut.runs){
   a.set(copy.subarray(last,u*3),pos);pos+=u*3-last;last=(u+n)*3
  }
  a.set(copy.subarray(last),pos);pos+=copy.length-last
  if(pos!==a.length-cut.count*3)throw Error('invalid mask')
  g.index.needsUpdate=true;g.setDrawRange(0,pos);v.cut={spec:cut,g,copy}
 }
 return bindings
}
