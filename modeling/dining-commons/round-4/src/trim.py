"""Resolve actual coplanar area at wall heads, panel returns and mitres before export.
Only same-normal faces in the same plane share ownership. No offset or global weld.
"""
from mesh import *
def partition():
 groups=defaultdict(list)
 # Face priority at a shared plane. Continuous membrane, then capping, then wall.
 order=['Roof','Green','Panel','Cap','Hem','Bead','Fold','Stone','Ashlar','Split','Base','Frame','Rib','Joint','Drip','Reveal','Gasket']
 for mat in order:
  for i,q in enumerate(pool.get(mat,[])):
   n=q[0,3:6];d=q[0,:3]@n
   if np.max(abs(q[:,:3]@n-d))>1e-7:continue
   groups[tuple(np.round([*n,d],7))].append((mat,i,q))
 replace={}
 for rec in groups.values():
  if len(rec)<2:continue
  n=rec[0][2][0,3:6];u=np.eye(3)[abs(n).argmin()];u-=n*(u@n);u/=np.linalg.norm(u)
  uv=np.array([u,np.cross(n,u)]).T
  polys=[Polygon(q[:,:3]@uv) for _,_,q in rec]
  if sum(p.area for p in polys)<.45:continue
  i,j=sh.STRtree(polys).query(polys)
  a=i>j
  if not a.any():continue
  cover=defaultdict(list)
  for k,l in zip(i[a],j[a]):
   if polys[k].intersection(polys[l]).area>1e-8:cover[k].append(polys[l])
  for k,clips in cover.items():
   m,i,old=rec[k]
   kept=sh.difference(polys[k],sh.union_all(clips),grid_size=1e-7)
   parts=[]
   # UV is affine on every source face, including the sloping returns.
   T=np.linalg.lstsq(np.c_[old[:,:3]@uv,np.ones(len(old))],old,rcond=None)[0]
   for g in sh.get_parts(kept):
    if g.area<1e-7:continue
    g=orient(g.simplify(1e-7))
    rings=[np.array(r.coords[:-1]) for r in [g.exterior,*g.interiors]]
    a=np.vstack(rings)
    for t in mapbox_earcut.triangulate_float64(a,np.cumsum(list(map(len,rings)),dtype='uint32')).reshape(-1,3):
     pts=a[t]
     if Polygon(pts).area<1e-7:continue
     parts.append(np.c_[pts,np.ones(3)]@T)
   replace[m,i]=parts
 for m in list(pool):
  pool[m]=[v for i,a in enumerate(pool[m]) for v in replace.get((m,i),[a])]
  if not pool[m]:del pool[m]


 # Test final float32 vertex positions, including the shipping quad diagonal.
 # Cancel opposed internal bedding faces and keep one owner of identical skins.
 seen={};omit=set()
 for m in pool:
  parts=pool[m]
  xyz=np.vstack(parts)[:,:3]
  xy=xyz[:,:2]@R+O-[155235,187849]
  packed=np.ascontiguousarray(np.c_[xy,xyz[:,2]-35].astype('<f4')).view('V12').ravel()
  start=0
  for i,q in enumerate(parts):
   for j,ids in enumerate([(0,1,2),(0,2,3)][:len(q)-2]):
    key=tuple(sorted(packed[start+u].tobytes() for u in ids))
    if key in seen:
     a,b,c=seen[key]
     if pool[a][b][0,3:6]@q[0,3:6]<0:
      omit.add((a,b,c));del seen[key]
     omit.add((m,i,j))
    else:seen[key]=(m,i,j)
   start+=len(q)
 for m in pool:
  out=[]
  for i,q in enumerate(pool[m]):
   cut=[(m,i,j) in omit for j in range(len(q)-2)]
   if not any(cut):out.append(q)
   elif len(q)==4 and not all(cut):out.append(q[[0,2,3] if cut[0] else [0,1,2]])
  pool[m]=out
