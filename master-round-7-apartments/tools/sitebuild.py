"""Livingston Apartments, local metric paving inlays preserving the shared elevation surface."""
from frame import *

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
 name=name or 'Site7 / ABC '+k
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

# Work in the same horizontal frame as the inherited passage floors.
from groundread import glb as read_mesh
import struct
union=sh.union_all
# Each patch spans two ends of a change in grade. Width precedes run here.
ties=[
 ('C street',1,151.56,160.00,9.89,15.60,'Sand'),
 ('C garden',0,29.74,37.11,98.044,101.54,'Concrete'),
 ('C entry',1,152.15,158.79,35.89,39.312,'Sand'),
 ('C parking',1,152.12,158.51,54.78,60.69,'Pavers'),
 ('B garden',0,29.68,37.12,36.27,38.667,'Concrete'),
 ('Rear connection',0,60.24,62.51,34.4,50.46,'Concrete'),
 ('A diner',1,-114.18,-110.52,-101.54,-94.20,'Plaza'),
 ('A curb',0,-12.19,-8.98,-72.65,-70.30,'Plaza'),
 ('B curb',0,-12.19,-8.98,-60.9,-58.38,'Plaza')]
def bounds(axis,x,X,y,Y):return box(x,y,X,Y) if axis else box(y,x,Y,X)
def tie_region(t):return bounds(*t[1:6])
cross=union([tie_region(t) for t in ties[-2:]])
tie_area=union([tie_region(t) for t in ties])
# Materials cut into existing grades, separated from the ramp and slab work.
def design(name):
 if name.startswith('Streets /'):return [(None,cross)]
 if name.endswith('court joints'):return [(None,tie_area)]
 if name.startswith('Terrain / Unclassified'):return [(None,union([tie_region(t) for t in ties if t[0] in ("A diner","Rear connection","C parking")])),("Plaza",box(-114.42,-101.3,-108.65,-94.34)),('Plaza',box(-80.2,-3.2,-76.97,5.1))]
 if name.startswith('Paths / B parking'):return [('Pavers',box(-21.31,56.63,-14.50,60.29))]
 if name.startswith('Paths / B court'):return [('Sand',box(-21.29,36.5,-17.33,39.28))]
 if name.endswith('Borders'):
  if 'C Borders' in name:
   return [('Pavers',box(164.0,11.2,167.55,38.56)),('Pebbles',box(104.7,35.48,151.25,35.86)),('Beds',box(104.7,35.84,151.59,39.29))]
  return [('Beds',box(-14,35.36,24,39.18))]
 if name.endswith('lawns'):
  return [(None,tie_area),('Beds',union([box(110.53,54.6,152.1,56.18),box(158.54,54.6,181.1,56.18),box(-42.9,54.6,26.4,56.93),box(-135.85,-130.4,-131.72,-104.8)]))]
 if name.endswith('Paving'):
  if 'C Paving' in name:
   return [(None,tie_area),('Pebbles',Polygon([(108.4,30.5),(125.1,31.35),(150.26,31.53),(150.26,32.49),(125.1,31.79),(108.4,30.96)])),
           ('Pavers',box(159.84,11,167.56,38.56)),('Clay',union([box(150.2,y,159.85,y+.28) for y in (15.69,21.98,28.22,35.12)])),
           ('Sand',box(150.15,9.95,159.87,39.28)),('Concrete',box(98.08,30.7,150.19,35.53))]
  return [(None,tie_area),('Sand',box(-25,10.77,-14.1,39.04)),('Concrete',box(-14.1,31.6,38.62,35.53))]
 if name.endswith('A covered walks'):return [(None,tie_region(ties[6]))]
 # Only the general public walks remain.
 mouth=[('Pavers',box(u,-7,u+1,-5.19)) for u in range(-22,-16)]
 return [(None,tie_area),*mouth,
   ('Brick',union([box(-114.94,-63.88,-108.48,-4.56),box(-114.78,-11.77,-78.05,-4.43),box(-78.05,-6.9,-75.77,4.41)])),
   ('Clay',union([box(-114.56,y,-76.75,y+.24) for y in [-64.1,-42.52,-19.07]])),
   ('Plaza',union([box(-114.68,-63.98,-76.85,-4.43),box(-101.47,-97.66,-76.7,-64.12),box(-76.92,-13.13,-70.3,-7.92)])),
   ('Pavers',union([box(-133,-95.1,-125.5,-89.64),box(-135.1,-75.27,-126.3,-70.18),box(-58.44,-15.92,-4.1,-4.81),
                    box(151.41,-12.15,160.12,-5.69),box(51.03,30.66,85.87,36.54)])),
   ('Concrete',union([box(-56.93,-14.98,182,-12.5),box(-21.99,-12.66,-16.45,-5.39),
                        box(53.01,-12.53,57.66,61.52),box(79.71,-12.56,83.11,61.52),box(-54.35,60.23,182.66,62.63)]))]
def fill(q,h):
 # Both side edges also get a short return to the previous height.
 x,X,y,Y,mat=q[2:]
 axis=q[1]
 t,r=np.meshgrid(np.linspace(x,X,1+int(np.ceil((X-x)/.118))),np.linspace(y,Y,1+int(np.ceil((Y-y)/.116))))
 pts=lambda a,b:np.stack((a,b) if axis else (b,a),-1)
 edge=lambda a:xyheight(pts(t[0],np.full_like(t[0],a)),h)
 lo=edge(y);hi=edge(Y)
 f=(r-y)/(Y-y)
 z=lo+(hi-lo)*f
 # End ties are sampled above. Keep the court landings level across the doors.
 if q[0]=='C parking':z=lo+(hi-lo)*np.clip((r-55.26)/(Y-55.26),0,1)
 if q[0]=='C entry':z=lo+(hi-lo)*np.clip((r-y)/(38.94-y),0,1)
 f=np.clip(np.minimum(t-x,X-t)/(.49 if 'curb' in q[0] else .24),0,1)
 if q[0] in ('C street','C garden'):f=np.clip(np.minimum(t-x,X-t)/.17,0,1)
 m=f<1
 z[m]=z[m]*f[m]+xyheight(pts(t[m],r[m]),h)*(1-f[m])
 v=np.concatenate([pts(t,r),z[:,:,None]],2)
 a,b,c,d=[p.reshape(-1,3) for p in (v[:-1,:-1],v[:-1,1:],v[1:,1:],v[1:,:-1])]
 ts=np.vstack([np.stack(s,1) for s in [(a,b,c),(c,d,a)]])
 if not axis:ts=ts[:,::-1]
 return ts
def meet_passages(ats,offset):
 # The outer walks and the passage slabs were generated with slightly different
 # edge slopes. Take the slab line at each mouth, keeping the walk's own height.
 p=leg(ats['POSITION']+offset);x,y,_=p.copy().T
 for axis,target,across in [
   (0,38.73134-.00590*(y-34)+.00005,(y>29.9)&(y<37.2)),
   (0,86.29540-.01396*(y-34)+.00005,(y>31.7)&(y<37.2)),
   (1,-5.62502+.01091*(x-154)+.00005,(x>=151.5)&(x<=160.02)),
   (1,-5.33608-.015435*(x+18)+.00005,(x>=-22.94)&(x<=-14.7))]:
  sel=across&(abs(p[:,axis]-target)<.003)
  p[sel,axis]=np.maximum(p[sel,axis],target[sel])
 ats['POSITION']=(gl(p)-offset).astype('f')

def paint_crossing(changed,offsets,host):
 # Clip each stripe to the sloping road facets before raising the paint by 1 mm.
 for name,ats,idx in read_mesh(source,lambda n:n=='Streets / Crossings'):
  a=leg(ats['POSITION']+offsets[name])[idx];x,y=a[:,:,:2].mean(1).T
  sel=(abs(x+65.5)<6)&(abs(y+10.56)<4)
  stripes=sh.polygons(a[sel,:,:2])
  j,i=host.tree.query(stripes,predicate='intersects')
  road=host.names[i]=='Streets / Pavement';j,i=j[road],i[road]
  clips=sh.intersection(stripes[j],host.polys[i])
  assert abs(sh.area(clips).sum()-sh.area(stripes).sum())<1e-4
  k,w=pieces(clips,host.t[i])
  fitted=w@host.t[i[k]];fitted[:,:,2]+=.001
  ids,keep=np.unique(idx[~sel].ravel(),return_inverse=True)
  v=np.vstack([ats['POSITION'][ids],gl(fitted).reshape(-1,3)-offsets[name]])
  changed[name]=emit(name,dict(POSITION=v,indices=np.r_[keep.ravel(),np.arange(len(ids),len(v))]))

def surface_build(host):
 changed={};out=defaultdict(list);removed=0;cut=defaultdict(float)
 names={'Terrain / Planting and lawns','Terrain / Unclassified ground','Terrain / B Borders','Terrain / C Borders',
  'Streets / Pavement','Streets / Curbs','Paths / Walks and forecourts','Paths / C Paving','Paths / B Paving',
  'Paths / C court joints','Paths / A covered walks','Paths / B court joints','Paths / B parking approach','Paths / B courtyard landing'}
 with source.open('rb') as h:
  h.seek(12);size=struct.unpack('<I',h.read(4))[0];h.seek(20);d=json.loads(h.read(size))
 offsets={n['name']:np.array(n.get('translation',[0,0,0])) for n in d['nodes']}
 for name,ats,idx in read_mesh(source,names.__contains__):
  assert name not in changed
  if name=='Paths / Walks and forecourts':meet_passages(ats,offsets[name])
  regions=design(name)
  p=leg(ats['POSITION']+offsets[name]);tri=p[idx];polys=sh.polygons(tri[:,:,:2])
  area=union([geom for _,geom in regions]);sh.prepare(area)
  fixed=~sh.intersects(area,polys)|(sh.area(polys)<1e-9)
  if fixed.all():continue
  ids=np.flatnonzero(~fixed);rem=polys[ids].copy()
  for key,region in regions:
   sel=np.flatnonzero(sh.intersects(rem,region))
   if not len(sel):continue
   sub=sh.intersection(rem[sel],region)
   rem[sel]=sh.difference(rem[sel],region)
   if key is None:
    cut[name]+=sh.area(sub).sum();continue
   j,w=pieces(sub,tri[ids[sel]])
   if len(j):out[key].append(w@tri[ids[sel[j]]])
  removed+=sh.area(polys[ids]).sum()-sh.area(rem).sum()
  j,w=pieces(rem,tri[ids])
  arrays={k:np.vstack([v,(w@v[idx[ids[j]]]).reshape(-1,v.shape[1])]) for k,v in ats.items()}
  full=np.vstack([idx[fixed],np.arange(len(p),len(arrays['POSITION'])).reshape(-1,3)])
  used,ix=np.unique(full.ravel(),return_inverse=True)
  attrs={k:v[used] for k,v in arrays.items()}
  if 'NORMAL' in attrs:
   ns=attrs['NORMAL'];ns/=np.linalg.norm(ns,axis=1)[:,None]
  changed[name]=emit(name,dict(indices=ix,**attrs))
 # Trim the vertical curb backing across both dropped curb mouths.
 for name,ats,idx in read_mesh(source,lambda n:n in ('Paths / Paving edges','Streets / Road edges','Terrain / Bed edges')):
  if name=="Paths / Paving edges":meet_passages(ats,offsets[name])
  t=leg(ats['POSITION']+offsets[name])[idx]
  x,y=t[:,:,:2].mean(1).T
  trim=((abs(x+70.4)<.04)|(abs(x+60.8)<.04))&(t[:,:,1].max(1)>-12.19)&(t[:,:,1].min(1)<-8.98)
  if not trim.any():continue
  ids,j=np.unique(idx[~trim].ravel(),return_inverse=True)
  changed[name]=emit(name,dict(indices=j,**{k:v[ids] for k,v in ats.items()}))
 paint_crossing(changed,offsets,host)
 for q in ties:
  ts=fill(q,host)
  if q[0]=='C parking':
   # 1014 shows a smooth landing up to the paired doors, then small pavers.
   apron=ts[:,:,1].mean(1)<56.53
   out['Concrete'].append(ts[apron]);ts=ts[~apron]
  out[q[-1]].append(ts)
 areas={};surfaces=[]
 for k,ts in out.items():
  t=np.vstack(ts)
  if k=='Pavers':
   # Follow the actual B portal at each slab joint. Blend to the plaza over
   # the next panel, leaving every building threshold and slab untouched.
   u,v=t[:,:,:2].transpose(2,0,1)
   edge=(u>-22.94)&(u<-14.74)&(abs(v+5.33608+.015435*(u+18))<.0002)
   t[edge,2]=xyheight(t[edge,:2]+[0,.0005],host)
  areas[k]=sh.area(sh.polygons(t[:,:,:2])).sum()
  surfaces.append((k,t))
  scale={'Brick':[1.69,1.69],'Pavers':[2.79,2.59],'Concrete':[3.62,3.62],'Pebbles':[.58,.58],'Beds':[2.85,2.85],'Clay':[1.76,1.76],'Sand':[3.66,3.66],'Plaza':[4.9,4.9]}
  mesh(k,t,t[:,:,:2]/scale[k])
 print('Areas',removed,areas,cut,'ties',tie_area.area,flush=True)
 assert abs(removed-sum(cut.values())+tie_area.area-sum(areas.values()))<.001
 Path('assets/inlays.json').write_text(json.dumps(dict(removed=removed,replaced=areas,trimmed=cut,joins=ties),indent=2))
 # Remove entire old shrub clusters where the owner shows exposed bike pavers
 # or a bare winter hedge. Do not remove plants elsewhere in the shared garden.
 from scipy.sparse import coo_matrix,csgraph
 patches=[]
 for n,ats,i in read_mesh(source,lambda n:n=='Furniture / Garden grasses'):
  v=leg(ats['POSITION']+offsets[n]);a=i.ravel();b=np.roll(i,1,axis=1).ravel()
  nc,lab=csgraph.connected_components(coo_matrix((np.ones(len(a)),(a,b)),shape=(len(v),)*2),directed=False)
  x,y=[np.bincount(lab,weights=q)/np.bincount(lab) for q in v[:,:2].T]
  overlap=((x>164)&(x<168)&(y>10)&(y<39))|((y>35.15)&(y<39.5)&(((x>106)&(x<152))|((x>-14.3)&(x<25))))
  ids,j=np.unique(i[~overlap[lab[i[:,0]]]].ravel(),return_inverse=True)
  patches.append(emit(n+str(len(patches)),dict(indices=j,**{k:d[ids] for k,d in ats.items()})))
 changed['Furniture / Garden grasses']=patches
 return changed,audit.Surface(surfaces)
if __name__=='__main__':surface_build(ground())
