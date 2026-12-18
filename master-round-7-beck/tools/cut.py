from geometry import *
from groundread import glb
import shapely as sh
from shapely import box
# Terminate the high surface inside the width of the retaining walls.
outline=sh.Polygon([(7.22,-.36),(17.46,-.36),(17.46,2.52),(17.60,2.52),
 (17.60,4.62),(12.12,4.62),(12.12,12.14),(8.70,12.14),(8.70,2.7),(7.22,2.7)])
patch=box(5.28,-.36,18.72,12.72)
join=box(17.46,-.36,18.72,2.595)
def cut():
 changed={};old=new=removed=0
 for name,ats,idx in glb(source,lambda n:n in ('Terrain / South Walkways','Terrain / South Lawns')):
  p=leg(ats['POSITION']);tri=p[idx];polys=sh.polygons(tri[:,:,:2])
  fixed=~sh.intersects(polys,patch)|(sh.area(polys)<1e-9)
  extra=defaultdict(list)
  for j in np.flatnonzero(~fixed):
   poly=polys[j];old+=poly.area
   tr=np.linalg.inv(np.c_[tri[j,:,:2],np.ones(3)])
   inner=poly.intersection(patch);removed+=inner.intersection(outline).area
   for region,kind in [(poly.difference(patch),'same'),(inner.intersection(join).difference(outline),'join'),
                       (inner.difference(outline).difference(join),'lawn')]:
    if region.area<1e-10:continue
    parts=sh.get_parts(sh.constrained_delaunay_triangles(region))
    parts=parts[sh.area(parts)>2.e-9];new+=sh.area(parts).sum()
    if not len(parts):continue
    a=sh.get_coordinates(parts).reshape(-1,4,2)[:,:3]
    flip=np.linalg.det(a[:,:2]-a[:,2:])>0
    a[flip]=a[flip,::-1]
    xy=a.reshape(-1,2)
    wt=np.c_[xy,np.ones(len(xy))]@tr
    q=wt@tri[j]
    if kind=='lawn':
     edge=(abs(q[:,1]-2.595)<1.e-6)&(q[:,0]>17.46)
     q[edge,2]+=((18.72-q[edge,0])/1.26).clip(0,1)*(35.27-q[edge,2])
    if kind=='lawn' and name.endswith('Walkways'):
     out['Turf'].extend(q.reshape(-1,3,3)[:,::-1]);continue
    if kind=='join':
     # A short tie to original triangles rising from the scanned end of the high path.
     alpha=((18.72-q[:,0])/1.26).clip(0,1)
     q[:,2]+=alpha*(35.27-q[:,2])
     out['Top'].extend(q.reshape(-1,3,3)[:,::-1]);continue
    for k,v in ats.items():extra[k].append(gl(q) if k=='POSITION' else wt@v[idx[j]])
  arrays={k:np.vstack([v,*extra[k]]) for k,v in ats.items()}
  count=len(arrays['POSITION'])
  full=np.vstack([idx[fixed],np.arange(len(p),count).reshape(-1,3)])
  used,ix=np.unique(full.ravel(),return_inverse=True)
  attrs={k:v[used] for k,v in arrays.items()}
  ns=attrs['NORMAL'];ns/=np.linalg.norm(ns,axis=1)[:,None]
  changed[name]=emit(name,dict(indices=ix,**attrs))
  print(name,'recut',np.sum(~fixed))
 assert abs(old-new-removed)<1.e-5 and abs(removed-outline.area)<.001,(old,new,removed)
 return changed
