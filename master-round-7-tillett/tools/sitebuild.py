"""Tillett 4146. Local U,V in metres from GIS vertex 26."""
from frame import *
from collections import defaultdict
from shapely import box,Polygon,LineString

west,east,bottom,top=-8.,18.45,-12.4,14.55
area=box(west,bottom,east,top)
def emit(key,attrs):
 d={}
 for k,v in attrs.items():
  f=key.replace(' / ','-').replace(' ','_')+'-'+k+'.bin'
  assert np.isfinite(v).all()
  np.asarray(v,dtype='<u4' if k=='indices' else '<f4').tofile('build/'+f)
  d[k]=f
 return d
def cut(boundary=area):
 changed={};removed=0.;inside=[]
 for name,ats,idx in glb(source,old):
  p=leg(ats['POSITION']);tri=p[idx];polys=sh.polygons(tri[:,:,:2])
  fixed=~sh.intersects(polys,area)|(sh.area(polys)<1e-10)
  extra=defaultdict(list)
  for j in np.flatnonzero(~fixed):
   poly=polys[j];clip=poly.difference(boundary)
   removed+=poly.area-clip.area
   if poly.area-clip.area>1e-10:
    inside.append(poly.intersection(area))
   if clip.area<1e-10:continue
   parts=sh.get_parts(sh.constrained_delaunay_triangles(clip))
   parts=parts[sh.area(parts)>2.e-10]
   if not len(parts):continue
   a=sh.get_coordinates(parts).reshape(-1,4,2)[:,:3]
   flip=np.linalg.det(a[:,:2]-a[:,2:])<0
   a[flip]=a[flip,::-1]
   xy=a.reshape(-1,2)
   onedge=(abs(xy[:,[0,1,0,1]]-area.bounds)<1.e-8).any(1)
   xy[onedge]=xy[onedge].round(6)
   wt=np.c_[xy,np.ones(len(xy))]@np.linalg.inv(np.c_[tri[j,:,:2],np.ones(3)])
   q=wt@tri[j]
   for k,v in ats.items():extra[k].append(gl(q) if k=='POSITION' else wt@v[idx[j]])
  arrays={k:np.vstack([v,*extra[k]]) for k,v in ats.items()}
  full=np.vstack([idx[fixed],np.arange(len(p),len(arrays['POSITION'])).reshape(-1,3)])
  used,ix=np.unique(full.ravel(),return_inverse=True)
  attrs={k:v[used] for k,v in arrays.items()}
  ns=attrs['NORMAL'];ns/=np.linalg.norm(ns,axis=1)[:,None]
  changed[name]=emit(name,dict(indices=ix,**attrs))
 print('cut',removed,'expected',area.area)
 assert abs(removed-area.area)<.007
 return changed,inside
# Tillett street frame in metres, x=U, y=V. Use shared grades outside the approach.
def axis(y):return 13.01-.346*y
def strip(a,b,y=0.,Y=10.65):
 return Polygon([(axis(v)+d,v) for d,v in [(a,y),(b,y),(b,Y),(a,Y)]])
def surfaces():
 return [('Brick',box(west,10.65,east,top)),('Walk',strip(-2.55,2.55)),
   ('Beds',strip(-6.2,-2.55)),('Beds',strip(2.55,7.2)),
   ('Concrete',box(-3.6,bottom,16.34,0)),('Concrete',box(west,-10.,-3.6,0.)),
   ('Beds',box(1.5,0,16.6,6.7)),('Turf',box(16.34,-4.15,east,10.65)),
   ('Turf',box(.8,6.7,16.34,10.65))]
def mesh(k,t,uv=None,name=None):
 v=gl(t).astype('f')
 normal=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]);length=np.linalg.norm(normal,axis=1)
 ok=length>1.e-9
 attrs=dict(POSITION=v[ok],NORMAL=(normal[ok]/length[ok,None]).repeat(3,axis=0),indices=np.arange(ok.sum()*3))
 if uv is not None:attrs['TEXCOORD_0']=uv[ok]
 name=name or 'Site7 / Tillett '+k
 additions[name]=emit(name,attrs)|{'material':k}
def xyheight(xy,ground):
 j,i=ground.tree.query(sh.points(xy),predicate='intersects')
 z=ground.t[i,2,2]+np.sum((xy[j]-ground.t[i,2,:2])*ground.slope[i],1)
 h=np.full(len(xy),-np.inf);np.maximum.at(h,j,z)
 assert np.isfinite(h).all()
 return h
def target(xy,oldz):
 x,y=xy.T;u=x-axis(y)
 # Piecewise centre and two crossfalls, informed by class 2 returns.
 knots=[0,1.5,3,5.5,6.8,7.55,8.5,9.5,10.65]
 z=np.interp(y,knots,[.391,.384,.39,.421,.411,.385,.350,.315,.300])+36
 slope=np.interp(y,knots,[.006,.006,.004,-.004,.003,.012,.025,.037,.04])
 fit=z+slope*u
 w=np.clip((4.42-abs(u))/1.87,0,1)*np.clip((y+.85)/.85,0,1)*np.clip((11.52-y)/1.2,0,1)
 # Low raised beds fall back to the existing bank behind the edging.
 lift=.032*np.clip((abs(u)-2.55)/.17,0,1)*np.clip((6.-abs(u))/1.3,0,1)*np.clip(np.minimum(y,10.65-y)/.19,0,1)
 return oldz+(fit-oldz)*w+lift*np.clip((east-x)/.8,0,1)
def surface():
 changed,inside=cut();g=ground()
 regions=surfaces()
 lines=[sh.boundary(p) for p in inside]+[area.boundary]+[p.boundary.intersection(area) for k,p in regions]
 for v in [-.85,0,.15,1.5,3,5.5,6.8,7.55,8.5,9.5,10.45,10.65,11.52]:
  lines.append(LineString([(west,v),(east,v)]))
 for a in [-4.42,-2.73,-2.55,0,2.55,2.73,4.42]:
  lines.append(LineString([(axis(y)+a,y) for y in [-.85,11.52]]))
 # Recut the retained host with all added profile knots on its boundary.
 # Otherwise float32 world coordinates can leave narrow cracks at T joints.
 rim=list(area.exterior.coords[:-1])
 for line in lines[len(inside)+1:]:
  for x,y in sh.get_coordinates(area.boundary.intersection(line)):
   rim.append((x,y))
 rim=sorted(set(rim),key=lambda xy:area.exterior.project(sh.Point(xy)))
 changed,_=cut(Polygon(rim))
 pieces=sh.get_parts(sh.polygonize(sh.get_parts(sh.union_all(lines,grid_size=1e-6))))
 parts=defaultdict(list)
 for cell in pieces:
  q=cell.representative_point()
  if not area.covers(q) or cell.area<1e-9:continue
  key=next((k for k,m in regions if m.covers(q)),None)
  if key is None:key='Concrete' if 'Walk' in g.sample(q.coords[0])[1] else 'Turf'
  tri=sh.get_parts(sh.constrained_delaunay_triangles(cell))
  parts[key].extend(sh.get_coordinates(tri[sh.area(tri)>1e-9]).reshape(-1,4,2)[:,:3])
 areas={};topfaces=[]
 for k,a in parts.items():
  t=np.array(a)
  flip=np.linalg.det(t[:,:2]-t[:,2:])<0;t[flip]=t[flip,::-1]
  areas[k]=float(sh.area(sh.polygons(t)).sum())
  xy=t.reshape(-1,2);z=target(xy,xyheight(xy,g))
  surf=np.c_[xy,z].reshape(-1,3,3)
  if k=='Brick':uv=t/[1.728,1.728]
  elif k=='Walk':uv=np.stack([(t[:,:,0]-axis(t[:,:,1])+2.55)/3.4,t[:,:,1]/(10.45/3)],-1)
  else:uv=t/[3.61,3.535]
  mesh(k,surf,uv);topfaces.append((k,surf))
 print(areas)
 assert abs(sum(areas.values())-area.area)<.001
 Path('assets/areas.json').write_text(json.dumps(areas,indent=2))
 return changed,audit.Surface(topfaces)
def edging(g):
 # Six precast lengths on either side with recessed end joints and square returns.
 tris=[]
 def face(a,b,c,d):tris.extend([[a,b,c],[a,c,d]])
 for side in [-1,1]:
  for i in range(6):
   v0=i*10.45/6;v1=(i+1)*10.45/6
   arr=[v0+.007,*np.arange(v0+.1,v1-.05,.16),v1-.007]
   rails=[]
   for v in arr:
    x=axis(v)+side*2.55
    z=g.sample([x,v])[0]
    rails.append([[x,v,z-.06],[x,v,z+.109],[x+side*.18,v,z+.109],[x+side*.18,v,z-.06]])
   for start,end in zip(rails,rails[1:]):
    for j in range(3):face(start[j],start[j+1],end[j+1],end[j])
   face(*rails[0]);face(*rails[-1][::-1])
 mesh('Curb',np.array(tris),name='Site7 / Tillett Curbs')
def footing():
 # Separate reversible site infill follows N3's actual four corners.
 corners=[sd([float(r['E']),float(r['N'])]) for r in site.rows(T/'foot-points.csv') if r['support']=='3' and r['probe']=='corner']
 tris=[]
 for p,q in zip(corners,np.roll(corners,1,axis=0)):
  a,b,c,d=[[*r,h] for r,h in [(p,36.21),(p,35.99),(q,35.99),(q,36.21)]]
  tris.extend([[a,b,c],[c,d,a]])
 mesh('Infill',np.array(tris),name='Tillett / N3 provisional infill')
def plants(g):
 from random import Random
 rng=Random(4146);u=rng.uniform
 prior=ground()
 rows=[]
 def plant(kind,x,y,h,r):
  z,name=(g if area.contains(sh.Point(x,y)) else prior).sample([x,y])
  assert name in ('Turf','Beds','Terrain / Fit Lawn'),(name,x,y)
  rows.append([kind,x,y,z,h,r,*en([x,y])])
 for sign in [-1,1]:
  for j in range(3):
   for i in range(12):
    y=.902+.80*i+u(-.04,.04)
    x=axis(y)+sign*(3.62+j*.78+u(-.06,.06))
    plant('hedge',x,y,u(.78,1.04)+j*.105,u(.65,.735) if not j else u(.72,.85))
 for x,y,h,r in [(19.45,2.75,11.8,3.45),(22.4,1.74,10.2,3.38),(25.5,2.1,8.9,3.14),(17.8,4.62,7.1,2.05),(23.1,4.65,8.7,3.5),(27.42,5.76,5.66,2.32)]:plant('pine',x,y,h,r)
 for x,y,nx,ny,step in [(17.28,1.23,9,5,1.21),(2.64,1.24,4,4,1.07),(15.64,7.26,4,2,1.28)]:
  for i in range(nx):
   for j in range(ny):
    X=x+i*step+u(-.18,.18);Y=y+j*step+u(-.15,.15)
    plant('shrub',X,Y,u(1.25,2.09),u(.87,1.18))
 with open('assets/planting.csv','w') as f:
  wr=csv.writer(f);wr.writerow(['kind','U','V','H','height_est','radius_est','E','N']);wr.writerows(rows)
 Path('build/plants.json').write_text(json.dumps(rows))
additions={}
if __name__=='__main__':
 changed,g=surface();edging(g);footing()
 plants(g)
 Path('build/spec.json').write_text(json.dumps(dict(added=additions,changed=changed)))
