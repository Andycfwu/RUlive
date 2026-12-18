"""Optional contact check against the provisional Carr export. Never insert it in the scene."""
from common import *
block=here/'build/carr.glb'
def triangles(p,want):
 a=np.concatenate([t for _,_,t in load(p,want)])
 a[:,:,:2]=a[:,:,:2]@np.array([[c,-s],[s,c]])+[155300,187845]
 return a
seat=triangles(block,lambda n:n=='RUL_CARR_F006_ArcadeSeat')
top=triangles(block,lambda n:n=="RUL_CARR_F006_Flags")[:,:,2].max()
deck=sh.convex_hull(sh.multipoints(seat[:,:,:2].reshape(-1,2)))
f6=sh.LineString(rings[4147][0][6:8])
edges=[sh.LineString([a,b]) for a,b in zip(deck.exterior.coords,list(deck.exterior.coords)[1:])]
strip=min([l for l in edges if l.length>f6.length*.7],key=lambda l:l.hausdorff_distance(f6))
ground=triangles(here/'assets/Ground.glb',lambda n:True)
tri=sh.polygons(ground[:,:,:2])
ix=np.where(sh.intersects(tri,deck))[0]
cut,idx=sh.get_coordinates(sh.intersection(tri[ix],deck),return_index=True)
t=ground[ix[idx]]
z=t[:,0,2]+np.sum((cut-t[:,0,:2])*np.linalg.solve(t[:,1:,:2]-t[:,:1,:2],(t[:,1:,2]-t[:,:1,2])[...,None])[:,:,0],axis=1)
front=sh.distance(sh.points(cut),strip)<1e-5
report={'file':str(block.relative_to(root)),'sha256':hashlib.sha256(block.read_bytes()).hexdigest(),'top_H':float(top),'min_ground_H':float(z.min()),'max_ground_H':float(z.max()),'front_edge':list(strip.coords),'front_gap_range_m':[float(top-z[front].max()),float(top-z[front].min())]}
print(report)
(here/'assets/carr-study.json').write_text(json.dumps(report,indent=2))
from collections import defaultdict
contacts=read(here/'build/lucy.csv')
tree=sh.STRtree(tri)
groups=defaultdict(list)
out=[]
for row in contacts:
 pt=en(row)
 ix=tree.query(sh.Point(pt),predicate='intersects')
 t=ground[ix]
 assert len(t)
 z=t[:,0,2]+np.sum((pt-t[:,0,:2])*np.linalg.solve(t[:,1:,:2]-t[:,:1,:2],(t[:,1:,2]-t[:,:1,2])[...,None])[:,:,0],axis=1)
 delta=float(row['H'])-z.max()
 groups[row['feature']].append(delta)
 out.append([row['id'],row['feature'],*pt,row['H'],round(z.max(),5),round(delta*1000,1)])
with (here/'assets/4153-contacts.csv').open('w') as f:
 w=csv.writer(f);w.writerow('id feature E N proposed_H terrain_H gap_mm'.split());w.writerows(out)
summary={k:dict(n=len(v),range_mm=np.round([min(v)*1000,max(v)*1000],1).tolist()) for k,v in groups.items()}
print(summary)
(here/'assets/drafts.json').write_text(json.dumps(dict(hashes={k:hashlib.sha256((here/'build'/k).read_bytes()).hexdigest() for k in ['carr.glb','lucy.glb','lucy.csv']},lucy=summary),indent=2))
