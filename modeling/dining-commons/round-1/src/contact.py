"""Independently read all junction corners, approaches and ancillary site meshes."""
from intersect import *
from collections import Counter
from controls import *
B,bn=whole('bridge/model.glb')
H,hn=whole('model.glb')
for row in read('bridge/anchors.csv'):
 t=(np.array([float(row['trial_E']),float(row['trial_N'])])-O)@R.T
 err=np.linalg.norm(B.reshape(-1,3)[:,:2]-t,axis=1).min()
 print(row['end'],'export to design m',err)
 assert err<.00003
targets=[]
for k,f in doors.items():
 for r in read('landings.csv'):
  if r['entry']==k and abs(float(r['outward'])-f.landing)<.001:
   print(k,r['axis'],r['mesh'] or r['tie_basis'],r['trial_H'])
   assert r['mesh'].endswith(('Walkways','plazas')) or k=='Carr' and r['tie_basis']=='local class 2'
   targets.append(r)
assert len(targets)==9
g,gn=load()
ij=intersect(g,H)
print('Hall intersections with site triangles by hall material',Counter(hn[ij[:,1]].tolist()))
print('Hall intersections with site by site mesh',Counter(gn[ij[:,0]].tolist()))
other,n=whole(master,lambda s:not s.startswith(('RUL_LSC_','Terrain /','Paths /','Streets /','Trees')))
mask=((other.max(1)>[-32,-120,31])&(other.min(1)<[32,3,54])).all(1)
print('Other master triangles in local envelope',mask.sum(),Counter(n[mask].tolist()))
if mask.any():
 for tag,mesh in [('Dining',H),('Bridge',B)]:
  idx=intersect(other[mask],mesh)
  print(tag,'other contacts',Counter(n[mask][idx[:,0]].tolist()))
for material in sorted(set(hn[ij[:,1]])):
 ab=ij[hn[ij[:,1]]==material]
 low=np.maximum(g[ab[:,0]].min(1),H[ab[:,1]].min(1))
 high=np.minimum(g[ab[:,0]].max(1),H[ab[:,1]].max(1))
 print(material,'contact box U V H',low.min(0).round(3),high.max(0).round(3))
