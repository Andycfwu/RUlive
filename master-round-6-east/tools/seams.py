"""Check for dangling, duplicated or vertically split terrain edges near both sites."""
from common import *
pts=[]
for n,m,t in load(here/'assets/Livingston-fit.glb',lambda name:name.startswith('Terrain / Fit ')):
 t[:,:,:2]=t[:,:,:2]@np.array([[c,-s],[s,c]])+[155300,187845]
 pts.append(t)
p=np.concatenate(pts)
xyz,ix=np.unique(p.reshape(-1,3),return_inverse=True,axis=0)
ix=ix.reshape(-1,3)
edges=np.sort(np.column_stack((ix.ravel(),np.roll(ix,1,1).ravel())),1)
uniq,counts=np.unique(edges,return_counts=True,axis=0)
bad=xyz[uniq[counts!=2]]
mid=bad[:,:,:2].mean(axis=1)
summary={}
for k in (4147,4153):
 zone=polys[k].buffer(12)
 sel=sh.contains_xy(zone,*mid.T)
 print(k,sel.sum(),bad[sel][:4])
 summary[k]=dict(interior_unpaired_or_duplicate_edges=int(sel.sum()),band_m=12)
(here/'assets/seams.json').write_text(json.dumps(summary,indent=2))
assert not any(m["interior_unpaired_or_duplicate_edges"] for m in summary.values())
