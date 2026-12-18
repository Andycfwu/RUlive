"""Compare wall-head unions against upward visibility. Planar triangle unions."""
from intersect import *
from shapely import STRtree
from collections import Counter
def test(path,z):
 t,n=whole(path)
 x=t[:,1]-t[:,0];y=t[:,2]-t[:,0];up=np.cross(x,y)[:,2]>.0000001
 level=(np.abs(t[:,:,2]-z).max(1)<.0001)&up
 polys=sh.polygons(t[level,:,:2]);i,j=STRtree(polys).query(polys);m=i<j
 same=sh.intersection(polys[i[m]],polys[j[m]])
 area=sh.union_all(same[sh.area(same)>1e-7])
 # Only count cover triangles entirely above the plane. Conservative upper bound.
 over=sh.union_all(sh.polygons(t[up&(t[:,:,2].min(1)>z+.0001),:,:2]))
 visible=area-over
 print(path,z,'overlap',round(area.area,5),'covered above',round(area.area-visible.area,5),'potentially exposed',round(visible.area,5))
for path in ['../round-2/model.glb','model.glb']:
 for h in (39.749,44.080,39.88,51.773):test(path,h)
