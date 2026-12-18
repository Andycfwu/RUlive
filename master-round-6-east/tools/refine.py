"""Carr and Lucy Stone. Median-resistant local smoothing and linear gap fill."""
from common import *
from scipy.spatial import cKDTree
from scipy.interpolate import LinearNDInterpolator

train=np.load(here/'build/train.npy')
tree=cKDTree(train[:,:2])
# Build a continuous base for voids under roofs. Use median z at the actual
# return centroid to avoid snapping a steep bank to the center of an empty cell.
ij=np.floor(train[:,:2]).astype(int)
ix=np.lexsort((train[:,2],ij[:,1],ij[:,0]))
ids,first,count=np.unique(ij[ix],axis=0,return_index=True,return_counts=True)
centers=np.add.reduceat(train[ix,:2],first,axis=0)/count[:,None]
assert np.all(np.diff(first)>0) and np.array_equal(np.floor(centers),ids)
zz=train[ix,2]
medians=(zz[first+(count-1)//2]+zz[first+count//2])/2
def proximity(xy):
 d=np.full(len(xy),np.inf)
 for k in [4147,4153]:
  x0,y0,x1,y1=polys[k].bounds
  d=np.minimum(d,np.max(np.maximum([x0,y0]-xy,xy-[x1,y1]),1))
 return d
# Guard the convex hull outside both raw extraction windows using distant raster cells.
with rasterio.open(terrain/"ground.tif") as f:
 H=f.read(1); r,c=np.where(H!=-9999)
 ends=np.stack([154930.5+c,187759.5-r],axis=1)
 mask=(proximity(ends)>24)
 mask&=proximity(ends)<27
 gap=LinearNDInterpolator(np.vstack((centers,ends[mask]))-[155400,187450],np.r_[medians,H[r[mask],c[mask]]])
def refine(xy,h):
 # The full test band is at least 6 m inside the outer blend boundary.
 extent=proximity(xy)
 # Taper around the actual building rather than neighbouring rooftop voids.
 near=extent<18
 points=sh.points(xy[near])
 extent[near]=np.minimum(sh.distance(points,polys[4147]),sh.distance(points,polys[4153]))
 sel=extent<18
 if not sel.any():return h
 p=xy[sel];d,ix=tree.query(p,k=14)
 z=train[ix,2]
 w=1/(.055+d*d)**1.35
 mid=np.median(z[:,:7],axis=1)
 # Limit the influence of isolated gross returns without clipping real relief.
 w/=1+np.square(np.maximum(abs(z-mid[:,None])-.12,0)/.20)
 smooth=(w*z).sum(1)/w.sum(1)
 blend=np.clip((d[:,0]-.45)/.85,0,1)
 base=gap(p-[155400,187450])
 assert np.isfinite(base).all(),p[~np.isfinite(base)][:10]
 fine=smooth*(1-blend)+base*blend
 f=np.clip((extent[sel]-12)/6,0,1)
 h[sel]=h[sel]*f+fine*(1-f)
 return h

def subdivide(tiles):
 # Refine near the actual walls. Insert the same edge nodes in adjacent
 # coarser cells so material cuts and sloping ground share identical seams.
 box=sh.bounds(tiles)
 cx=(box[:,:2]+box[:,2:])/2
 size=np.full(len(tiles),3.)
 for k,step in [(4147,.5),(4153,.75)]:
  g=polys[k]
  band=g.buffer(13).difference(g.buffer(-5))
  sh.prepare(band)
  size[sh.intersects(band,tiles)]=step
 # Keep the original top seam and all original ground control tiles intact.
 size[box[:,3]>187574]=3
 fine=size<3
 results=[]
 for step in [.5,.75]:
  sel=size==step
  for dx in (1,2,3):
   for dy in (1,2,3):
    part=box[sel & (box[:,2]-box[:,0]==dx) & (box[:,3]-box[:,1]==dy)]
    if not len(part):continue
    xs=np.linspace(0,dx,int(np.ceil(dx/step))+1)
    ys=np.linspace(0,dy,int(np.ceil(dy/step))+1)
    a,b=np.meshgrid(xs[:-1],ys[:-1]);c,d=np.meshgrid(xs[1:],ys[1:])
    s=(part[:,None,:2]+np.stack([a.ravel(),b.ravel()],1)).reshape(-1,2)
    t=(part[:,None,:2]+np.stack([c.ravel(),d.ravel()],1)).reshape(-1,2)
    results.append(sh.box(*s.T,*t.T))
 cells=np.concatenate([tiles[~fine],*results])
 assert abs(sh.area(tiles).sum()-sh.area(cells).sum())<1e-4
 # Node the outer neighbours of fine tiles. For the 2m/3m cases,
 # all cells sharing the same original side have identical subdivisions.
 extras=sh.get_coordinates(np.concatenate(results))
 pts=np.unique(extras,axis=0)
 pts=pts[(pts%1==0).any(1)]
 coarse=cells[:sum(~fine)]
 p,i=sh.STRtree(coarse).query(sh.points(pts),predicate="touches")
 from collections import defaultdict
 edgepoints=defaultdict(list)
 for k,j in zip(p,i):edgepoints[j].append(pts[k])
 for j,q in edgepoints.items():
  ring=coarse[j].exterior
  verts=np.unique(np.vstack((np.asarray(ring.coords),q)),axis=0)
  cells[j]=sh.Polygon(verts[np.argsort(sh.line_locate_point(ring,sh.points(verts)))])
 return cells
