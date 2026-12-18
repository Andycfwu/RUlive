"""Remesh the path up to the existing arcade. Work in metres from GIS vertex 7."""
from frame import *
from collections import defaultdict
from shapely import box,Polygon,LineString
from scipy.interpolate import PchipInterpolator
west,east,bottom,top=-5.55,50.20,-7.65,10.8
area=box(west,bottom,east,top)
# 1 mm inset in the recessed perimeter joint. The building carries the finished flagstones.
covered=box(.471,-7.100,W-.471,-.181)
def emit(key,attrs):
 d={}
 for k,v in attrs.items():
  f=key.replace(' / ','-').replace(' ','_')+'-'+k+'.bin'
  assert np.isfinite(v).all()
  np.asarray(v,dtype='<u4' if k=='indices' else '<f4').tofile('build/'+f)
  d[k]=f
 return d
def cut():
 rim=[];changed={};removed=0.;beds=[]
 # Preserve grades along Tillett. Split each original triangle in its own
 # plane to replace only the surface material under the hedge and tree wells.
 mulch=sh.union_all([box(-3.36,-22.16,-.22,bottom),
  sh.Point(-5.93,-9.73).buffer(.91,quad_segs=9),
  sh.Point(-6.04,-19.8).buffer(1.05,quad_segs=9)])
 extent=area.union(mulch)
 for name,ats,idx in glb(source,old):
  p=leg(ats['POSITION']);tri=p[idx];polys=sh.polygons(tri[:,:,:2])
  if name.startswith('Site7'):
   assert area.contains(sh.box(*np.r_[p[:,:2].min(0),p[:,:2].max(0)])),name
   removed+=sh.area(polys).sum()
   continue
  fixed=~sh.intersects(polys,extent if 'Lawn' in name else area)|(sh.area(polys)<1e-10)
  extra=defaultdict(list)
  for j in np.flatnonzero(~fixed):
   poly=polys[j];clip=poly.difference(area)
   removed+=poly.area-clip.area
   if 'Lawn' in name and clip.intersects(mulch):
    bed=clip.intersection(mulch)
    if bed.area>1.e-9:
     parts=sh.get_parts(sh.constrained_delaunay_triangles(bed))
     a=sh.get_coordinates(parts).reshape(-1,4,2)[:,:3].copy()
     a=a[sh.area(parts)>1e-9]
     flip=np.linalg.det(a[:,:2]-a[:,2:])>0
     a[flip]=a[flip,::-1]
     xy=a.reshape(-1,2)
     wt=np.c_[xy,np.ones(len(xy))]@np.linalg.inv(np.c_[tri[j,:,:2],np.ones(3)])
     beds.extend((wt@tri[j]).reshape(-1,3,3))
     clip=clip.difference(mulch)
   if clip.area<1e-10:continue
   parts=sh.get_parts(sh.constrained_delaunay_triangles(clip))
   parts=parts[sh.area(parts)>2.e-10]
   if not len(parts):continue
   a=sh.get_coordinates(parts).reshape(-1,4,2)[:,:3]
   flip=np.linalg.det(a[:,:2]-a[:,2:])>0
   a[flip]=a[flip,::-1]
   xy=a.reshape(-1,2)
   wt=np.c_[xy,np.ones(len(xy))]@np.linalg.inv(np.c_[tri[j,:,:2],np.ones(3)])
   q=wt@tri[j]
   rim.extend(q[(np.abs(q[:,[0,1,0,1]]-area.bounds)<1e-7).any(1)])
   for k,v in ats.items():extra[k].append(gl(q) if k=='POSITION' else wt@v[idx[j]])
  arrays={k:np.vstack([v,*extra[k]]) for k,v in ats.items()}
  full=np.vstack([idx[fixed],np.arange(len(p),len(arrays['POSITION'])).reshape(-1,3)])
  used,ix=np.unique(full.ravel(),return_inverse=True)
  attrs={k:v[used] for k,v in arrays.items()}
  ns=attrs['NORMAL'];ns/=np.linalg.norm(ns,axis=1)[:,None]
  changed[name]=emit(name,dict(indices=ix,**attrs))
 print('cut',removed,'expected',area.area)
 assert abs(removed-area.area)<.007
 return changed,np.array(rim),np.array(beds)
arc=np.array([[-.181,7.88,12.97],[.38,7.95,13.0],[1.28,7.94,12.98],[3,7.79,12.77],[5.1,7.24,12.47],[6.78,6.34,12.05],[8.,5.23,11.12],[9.,3.75,10.47],[10.1,2.51,9.92],[10.8,2.357,9.57]])
l=PchipInterpolator(arc[:,0],arc[:,1]);r=PchipInterpolator(arc[:,0],arc[:,2])
def ribbon(a,b):
 y=np.linspace(-.181,top,75)
 return Polygon(np.vstack((np.c_[l(y)+a,y],np.c_[r(y[::-1])+b,y[::-1]])))
def zones():
 garden=Polygon([(0,.34),(8.4,.34),(8.4,10.8),(2.31,10.8),(1.7,8.22),(.2,5.92),(-.32,4.14),(-.32,1.8)])
 sideL=Polygon([(west,-2.16),(-4.85,-2.18),(-4.85,bottom),(-3.406,bottom),(-3.406,-6.62),(.7,-6.62),(.7,-.26),(west,-.334)])
 sideR=Polygon([(41.77,-6.56),(east,-6.39),(east,.666),(41.77,.56)])
 return [('Brick',ribbon(.30,-.29)),('Border',ribbon(-.08,.06)),('Coping',box(-.34,-.181,W+.39,.34)),
  ('Band',box(-.31,-7.10,.472,-.181)),('Band',box(W-.472,-7.1,W+.28,-.181)),
  ('Concrete',sideL.union(sideR).union(box(12.78,-.1,13.88,1.32))),
  ('Soil',garden),('Soil',box(-3.27,bottom,-.42,-6.62)),('Soil',box(43.11,bottom,46.45,-6.56)),('Turf',area)]
def target(x,y):
 e=edge(np.clip(x,.47,W-.47))
 # Interpolate around the two corners so the bank has no elevation jump
 # along the projected ends of the arcade once it clears the front piers.
 t=max(.47-x,x-(W-.47),0)
 side=np.interp(t,[0,.68,1.42,2.75,4.67,6.9,8.3],[e,e-.021,35.599,35.519,35.448,35.424,35.42] if x<.47 else [e,e-.022,35.566,35.541,35.491,35.42,35.37])
 if y<=-.18:return side
 wide=np.clip((abs(x-10.38)-2.78)/1.75,0,1)
 apron=e-np.interp(y,[-.18,.34,1.42,4,6,8,10.8],[0,.021,.062,.112,.174,.225,.335])
 if x<6:apron+=.038*np.clip((6-x)/2,0,1)*np.clip((y-3)/2,0,1)
 plateau=np.interp(x,[-2,0,4,7,12,16,20,27,37,41,44],[35.46,35.52,35.54,35.55,35.55,35.46,35.40,35.395,35.42,35.41,35.48])
 turf=plateau-.018*max(y-2.,0.)
 front=apron+wide*np.clip((y-.34)/1.27,0,1)*(turf-apron)
 # Preserve the small pad beneath the pickup cabinet.
 pad=np.clip(min((x-12.68)/.35,(14.16-x)/.44,(1.94-y)/.62),0,1)
 # Along the Dining concrete the lawn begins beyond D=.67.
 if x>39:pad=max(pad,np.clip(min((x-39)/1.7,(2.16-y)/1.46),0,1))
 front+=(apron-front)*pad
 return front+(side-front)*np.clip(t/1.74,0,1) + (side-e)*max(0,1-t/1.74)*np.clip((.85-y)/1.03,0,1)
def make():
 changed,rim,beds=cut();oldground=ground()
 frame=[]
 for u,v in zip(area.exterior.coords,list(area.exterior.coords)[1:]):
  a=int(u[0]!=v[0]);q=rim[abs(rim[:,a]-u[a])<.000001,:2]
  q=q[(q[:,1-a]>min(u[1-a],v[1-a]))&(q[:,1-a]<max(u[1-a],v[1-a]))]
  frame.extend([u,*q[(q[:,1-a]*np.sign(v[1-a]-u[1-a])).argsort()]])
 poly=Polygon(np.round(frame,6));shapes=zones()
 borders=[poly.boundary,covered.boundary]+[z.boundary.intersection(area) for _,z in shapes[:-1]]
 # Split at every profile break before triangulating adjacent regions.
 for x in sorted(set([-.31,.47,1.34,7.5,8.11,10.13,12.15,13.70,14.42,15.14,27.41,28.85,35.,40.945,W-.47,W+.28,*np.arange(-5.,50.2,.95)])):
  borders.append(LineString([(x,bottom),(x,top)]))
 for y in [-7.1,-6.56,-5.6,-4.5,-3.4,-2.35,-1.36,-.55,-.181,-.18,.34,.78,1.32,1.98,2.9,3.82,4.6,5.4,6.1,6.9,7.34,8,8.85,9.4,10.1]:
  borders.append(LineString([(west,y),(east,y)]))
 union=sh.union_all(borders,grid_size=1e-6)
 pieces=sh.get_parts(sh.polygonize(sh.get_parts(union)))
 parts=defaultdict(list)
 for cell in pieces:
  q=cell.representative_point()
  if covered.contains(q) or not area.covers(q):continue
  key=next(k for k,m in shapes if m.covers(q))
  for f in sh.get_parts(sh.constrained_delaunay_triangles(cell)):
   if f.area>1e-9:parts[key].append(np.array(f.exterior.coords)[:3])
 @lru_cache(None)
 def height(x,y):
  z=oldground.sample([x,y])[0]
  assert np.isfinite(z),(x,y)
  weight=np.clip(min((x-west)/1.4,(east-x)/1.34,(y-bottom)/.55,(top-y)/4.85),0,1)
  weight*=1-np.clip(max(.47-x,x-(W-.47))/1.74,0,1)*np.clip((y-.68)/2.5,0,1)
  # The old ground has a local spike just inside the Dining path.
  # Extend the fit to the far side of it, staying coincident at the cut.
  return z+weight*(target(x,y)-z)
 add={};areas={};surfs=[]
 for k,arr in parts.items():
  xy=np.array(arr)
  flip=np.linalg.det(xy[:,:2]-xy[:,2:])>0
  xy[flip]=xy[flip,::-1]
  areas[k]=float(sh.area(sh.polygons(xy)).sum())
  xy=xy.reshape(-1,2);p=np.c_[xy,[height(*a) for a in xy]]
  if k=='Soil':
   p=np.vstack((p,beds.reshape(-1,3)));xy=p[:,:2]
  t=gl(p).reshape(-1,3,3)
  normal=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);assert min(normal[:,1])>0
  normal/=np.linalg.norm(normal,axis=1)[:,None]
  uv=xy.copy()
  if k=='Brick':
   uv[:,0]-=.65*(l(uv[:,1])-7.88);uv/=1.64
  elif k in ['Border','Coping','Band']:
   uv/=1.98
   if k=='Border':uv[:,0]=.20
  else:uv/=3.28
  n='Site7 / Carr '+k
  add[n]=dict(material=k,**emit(n,dict(POSITION=t,NORMAL=normal.repeat(3,axis=0),TEXCOORD_0=uv,indices=np.arange(len(p)))))
  surfs.append((n,p.reshape(-1,3,3)))
 assert abs(sum(areas.values())+covered.area-area.area)<.001,areas
 areas['Tillett mulch outside patch']=float(sh.area(sh.polygons(beds[:,:,:2])).sum())
 Path('assets/areas.json').write_text(json.dumps(areas,indent=2))
 return changed,add,audit.Surface(surfs)
