"""100 Rock, local metric paving inlays preserving the shared elevation surface."""
from frame import *
import relief
from collections import defaultdict
from shapely import box,Polygon,LineString

from shapely import Point
additions={}
def emit(key,attrs):
 d={}
 for k,v in attrs.items():
  f=key.replace(' / ','-').replace(' ','_')+'-'+k+'.bin'
  assert np.isfinite(v).all()
  np.asarray(v,dtype='<u4' if k=='indices' else '<f4').tofile('build/'+f)
  d[k]=f
 return d
def mesh(k,t,uv=None,name=None):
 v=gl(t).astype('f')
 normal=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]);length=np.linalg.norm(normal,axis=1)
 ok=length>1.e-9
 attrs=dict(POSITION=v[ok],NORMAL=(normal[ok]/length[ok,None]).repeat(3,axis=0),indices=np.arange(ok.sum()*3))
 if uv is not None:attrs['TEXCOORD_0']=uv[ok]
 name=name or 'Site7 / Rock '+k
 additions[name]=emit(name,attrs)|{'material':k}
def xyheight(xy,ground):
 j,i=ground.tree.query(sh.points(xy),predicate='intersects')
 z=ground.t[i,2,2]+np.sum((xy[j]-ground.t[i,2,:2])*ground.slope[i],1)
 h=np.full(len(xy),-np.inf);np.maximum.at(h,j,z)
 assert np.isfinite(h).all()
 return h

# Subdivide in plan and interpolate on each host triangle. No second ground skin.
def pieces(shapes,tri):
 p,j=sh.get_parts(sh.constrained_delaunay_triangles(shapes),return_index=True)
 keep=sh.area(p)>1.e-10
 xy=sh.get_coordinates(p[keep]).reshape(-1,4,2)[:,:3]
 j=j[keep];flip=np.linalg.det(xy[:,:2]-xy[:,2:])<0
 xy[flip]=xy[flip,::-1]
 homogeneous=lambda a:np.concatenate([a,np.ones_like(a[:,:,:1])],2)
 w=homogeneous(xy)@np.linalg.inv(homogeneous(tri[j,:,:2]))
 return j,w

treewells=[(35.77,53.93),(36.28,69.87),(36.09,93.38)]
gold=[(93.56,9.58,7.3),(92.78,14.42,7.5),(93.32,23.25,7.1),(93.15,35.84,8.3)]
grove=[(57.26,53.72),(57.12,59.47),(59.91,48.9),(65.79,48.94)]
for j in range(7):
 for i in range(5):
  if (j==0 and i in [0,4]) or (j==6 and i in [1,3]):continue
  grove.append((67.85+3.83*i,49.8+3.78*j))
parking=[(-3.14,47.63),(-2.83,56.83),(-3.19,66.06),(-7,42.25)]
# Replace three summer proxies only where the December evidence covers the grove.
retained=[(70.703,72.068,4.35),(80.703,71.977,4.55),(91.159,56.082,5.82)]
def winter(changed):
 for name,ats,idx in glb(source,lambda n:n in ('Trees / Crowns','Trees / Southern stems')):
  t=leg(ats['POSITION'])[idx]
  # Confirm pruning does not split an indexed component.
  from scipy.sparse import coo_matrix,csgraph
  e=idx.ravel();f=np.roll(idx,1,axis=1).ravel()
  _,ids=csgraph.connected_components(coo_matrix((np.ones(len(e)),(e,f)),shape=(len(ats["POSITION"]),)*2),directed=False)
  # Separate branch and crown pieces can have independent indices. Select entire
  # local trees by their non-overlapping bounds and verify the counts.
  mask=np.zeros(len(t),bool)
  for x,y,_ in retained:
   group=(np.linalg.norm(t[:,:,:2].mean(1)-[x,y],axis=1)<4.67)
   assert group.sum()==(126 if name.endswith('Crowns') else 56),(name,x,group.sum())
   mask|=group
  assert not np.intersect1d(ids[idx[mask]],ids[idx[~mask]]).size
  used,ix=np.unique(idx[~mask].ravel(),return_inverse=True)
  attrs={k:v[used] for k,v in ats.items()}
  if 'COLOR_0' in attrs:
   assert attrs['COLOR_0'].max()>1 and attrs['COLOR_0'].max()<=255
   attrs['COLOR_0']=attrs['COLOR_0']/255.
  changed[name]=emit(name,dict(indices=ix,**attrs))

def zones(road):
 union=sh.union_all
 if road:
  # Markings tied to existing trial curb lines. Paint and flush brick only.
  island=Polygon([(43.33,-9.56),(48.41,-9.56),(46.53,-1.95),(46.01,-1.95)]).buffer(.19)
  edge=LineString([(42.83,-10.03),(46.10,2.4),(46.10,24.85)]).buffer(.066)
  side=LineString([(48.91,-10.03),(46.40,2.4),(46.40,24.85)]).buffer(.066)
  strokes=[edge,side,LineString([(42.83,-10.03),(48.91,-10.03)]).buffer(.064)]
  for y in [-1.2,.36]:
   w=(2.4-y)*.22+.13
   strokes.append(LineString([(46.25-w,y),(46.25,y+.55),(46.25+w,y)]).buffer(.098))
  strokes.extend([box(x-.064,29.8,x+.064,77) for x in (46.1,46.4)])
  stripes=[box(x,25.46,x+.37,29.16) for x in np.linspace(40.74,51.39,13)]
  stripes.extend([box(x,33.5,x+.115,76.77) for x in (41.82,50.52)])
  return [('Brick',island.buffer(-.16)),('Concrete',island),('Yellow',union(strokes)),('White',union(stripes))]
 def slab(x,y,w,d):return box(x-w/2,y-d/2,x+w/2,y+d/2)
 sites=[*parking,*grove,*[(x,y) for x,y,h in retained]]
 beds=[Point(x,y).buffer(.59,quad_segs=6) for x,y in sites]
 beds.extend([relief.bounds,box(85.96,26.69,87.34,32.22),
  box(1.05,1.78,28.1,4.84),box(1.05,4.8,2.24,13.08),
  box(29.48,5.7,35.36,8.5),box(33.65,8.49,35.36,16.41),box(8.48,11.81,15.16,14.06)])
 brick=[box(x,1.48,x+.85,25.19) for x in (39.45,52.2)]
 edge=[(52.2,1.48),(52.2,-5),(52.49,-7),(53.01,-9),(53.67,-12),(54.38,-14),(55.35,-16),(56.72,-18),(57.59,-19)]
 brick.append(Polygon(edge+[(x+.85,y) for x,y in edge[::-1]]))
 brick.extend([box(x,29.44,x+.85,76.8) for x in (39.45,52.2)])
 return [
 ('Warning',union([slab(x,27.31,.63,2.06) for x in [39.94,52.56]])),
 ('Grate',union([slab(x,y,1.56,1.56) for x,y in treewells])),
 ('Beds',union(beds)),
 ('Brick',union(brick)),
 ('Pebbles',union([box(91.12,-.31,91.48,42.2),box(86.86,-.31,91.2,0),box(86.55,-1.9,86.86,0),box(59.35,-2.11,86.86,-1.8),box(57.11,-1.83,59.34,4.95)])),
 ('Concrete',union([Polygon(edge+[(x+3.32,y) for x,y in edge[::-1]]),box(52.19,-1.84,55.52,76.86),box(55.52,45.12,56.48,78.34),
   box(55.45,45.12,97.75,48.57),box(55.45,76.80,98,80.18),
   box(94.99,48,97.35,52.22),box(36.87,1.5,40.31,76.86),
   box(16.23,43.49,24.28,45.43),box(79.28,13.81,80.86,20.18)])),
 ('Pavers',union([box(55.51,-1.84,59.35,20.24),box(59.35,-1.82,86.55,.04),box(59.34,20.19,91.13,45.16),
                  box(79.35,0,91.13,20.23),box(55.51,20.19,59.42,45.16),
                  box(.84,1.5,36.88,45.36)]))]
def surface_build():
 changed={};out=defaultdict(list);removed=0
 names=['Fit Asphalt','Fit Lawn','Fit WalkSouth','South Walkways','South Lawns']
 for name,ats,idx in glb(source,lambda n:n.removeprefix('Terrain / ') in names):
  regions=zones(name.endswith('Asphalt'))
  p=leg(ats['POSITION']);tri=p[idx];polys=sh.polygons(tri[:,:,:2])
  area=sh.union_all([geom for _,geom in regions])
  sh.prepare(area)
  fixed=~sh.intersects(area,polys)|(sh.area(polys)<1e-9)
  if fixed.all():continue
  ids=np.flatnonzero(~fixed);rem=polys[ids].copy()
  for key,region in regions:
   sel=np.flatnonzero(sh.intersects(rem,region))
   if not len(sel):continue
   sub=sh.intersection(rem[sel],region)
   rem[sel]=sh.difference(rem[sel],region)
   j,w=pieces(sub,tri[ids[sel]])
   if len(j):out[key].append(w@tri[ids[sel[j]]])
  removed+=sh.area(polys[ids]).sum()-sh.area(rem).sum()
  j,w=pieces(rem,tri[ids])
  arrays={k:np.vstack([v,(w@v[idx[ids[j]]]).reshape(-1,v.shape[1])]) for k,v in ats.items()}
  full=np.vstack([idx[fixed],np.arange(len(p),len(arrays['POSITION'])).reshape(-1,3)])
  used,ix=np.unique(full.ravel(),return_inverse=True)
  attrs={k:v[used] for k,v in arrays.items()}
  ns=attrs['NORMAL'];ns/=np.linalg.norm(ns,axis=1)[:,None]
  changed[name]=emit(name,dict(indices=ix,**attrs))
 areas={}
 for k,ts in out.items():
  t=np.vstack(ts)
  if k=='Beds':t=relief.shape(t)
  areas[k]=sh.area(sh.polygons(t[:,:,:2])).sum()
  scale={'Brick':[1.69,1.69],'Pavers':[3.68,3.20],'Concrete':[3.62,3.62],'Pebbles':[.58,.58],'Beds':[2.85,2.85]}
  mesh(k,t,t[:,:,:2]/scale[k] if k in scale else None)
 print(removed,areas,flush=True)
 assert abs(removed-sum(areas.values()))<.001
 Path('assets/inlays.json').write_text(json.dumps(dict(removed=removed,replaced=areas),indent=2))
 winter(changed)
 return changed
if __name__=='__main__':surface_build()
