from core import *
from surface_read import load,c,s
conflicts=[]
pos=list(csv.DictReader(open('assets/placements.csv')))
q=np.array([[float(r['E'])-155000,float(r['N'])-187000,float(r['base_H'])] for r in pos])
xy=sh.points(q[:,:2]);test=sh.STRtree(xy)
for n,k,t in load('assets/Livingston.glb',lambda n:n.startswith(('RUL_','Trees / Trunk','Trees / Southern','Furniture / Disc lights'))):
 t[:,:,:2]=t[:,:,:2]@np.array([[c,-s],[s,c]])+[300,845]
 lo,hi=t[:,:,:2].min((0,1)),t[:,:,:2].max((0,1))
 hits=test.query(sh.box(*lo,*hi).buffer(.5))
 if not len(hits):continue
 g=sh.polygons(t[:,:,:2]);tree=sh.STRtree(g)
 for j in hits:
  v=tree.query(xy[j],predicate='dwithin',distance=.37)
  if not len(v):continue
  v=v[(t[v,:,2].min(1)<q[j,2]+(4.2 if pos[j]['item']=='pole light' else 1.16))&(t[v,:,2].max(1)>q[j,2]+.1)]
  if len(v):conflicts.append((pos[j]['item'],q[j,:2],n,k))

assert not conflicts,conflicts
print(len(pos),'placement centres checked against selected existing obstructions')
