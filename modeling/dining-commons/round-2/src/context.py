"""Disposable surface for reviewing elevations beyond master coverage. Never exported with a building."""
from terrain import *
from mesh import *
tri,n=load()
m=(tri[:,:,2].max(1)>32)&(abs(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])[:,2])>.000001)
covered=sh.union_all(sh.polygons(tri[m,:,:2]))
cells,_=rows();pts=cells[cells[:,3]==2,:3]
# Grid is already median class 2, 1 metre cell centers. Local fit only in holes.
xy=np.array([(x,y) for x in np.arange(-46,59,1.5) for y in np.arange(-135,-17,1.5)])
xy=xy[~sh.contains_xy(covered,*xy.T)]
heights=[]
for x,y in xy:
 r=((pts[:,:2]-[x,y])**2).sum(1)
 idx=np.argpartition(r,7)[:8];d=np.sqrt(r[idx].min())
 heights.append(np.average(pts[idx,2],weights=1/(.2+r[idx])) if d<10 else np.nan)
lut={tuple(a):v for a,v in zip(xy,heights)}
colors['Study']='b5b39f'
for x,y in xy:
 q=[(x,y),(x+1.5,y),(x+1.5,y+1.5),(x,y+1.5)]
 if not all(np.isfinite(lut.get(pt,np.nan)) for pt in q):continue
 if covered.intersects(Polygon(q)):continue
 for ii in [(0,1,2),(0,2,3)]:face('Study',[[*q[i],lut[q[i]]] for i in ii])
save({},'.work/context.glb','REVIEW_ONLY')
