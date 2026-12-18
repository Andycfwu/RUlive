"""Lucy Stone courts. U points SE, V points NE. Metres, NAVD88."""
from frame import *
from collections import defaultdict
from shapely import box,Polygon,LineString

from shapely import Point
# Preserve the completed Tillett cut and all streets.
area=sh.union_all([box(-41,-.78,33,47.5),box(-28.77,-33.96,33,2),box(17.91,-46.1,34,-32.),box(21,-38,45,30),box(33,-55,73,3),box(61,-69,104,-33)])
C=np.array([-3.77,-3.82]);D=np.array([48.47,-46.98])
additions={}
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
   onedge=sh.distance(sh.points(xy),area.boundary)<1.e-8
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
def mesh(k,t,uv=None,name=None):
 v=gl(t).astype('f')
 normal=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]);length=np.linalg.norm(normal,axis=1)
 ok=length>1.e-9
 attrs=dict(POSITION=v[ok],NORMAL=(normal[ok]/length[ok,None]).repeat(3,axis=0),indices=np.arange(ok.sum()*3))
 if uv is not None:attrs['TEXCOORD_0']=uv[ok]
 name=name or 'Site7 / Lucy '+k
 additions[name]=emit(name,attrs)|{'material':k}
def xyheight(xy,ground):
 j,i=ground.tree.query(sh.points(xy),predicate='intersects')
 z=ground.t[i,2,2]+np.sum((xy[j]-ground.t[i,2,:2])*ground.slope[i],1)
 h=np.full(len(xy),-np.inf);np.maximum.at(h,j,z)
 assert np.isfinite(h).all()
 return h
def disk(c,r):return Point(c).buffer(r,quad_segs=48)
def path(w,*p):return LineString(p).buffer(w/2,cap_style='flat',join_style='mitre')
def arc(c,r,a,b,n=65):
 t=np.deg2rad(np.linspace(a,b,n))
 return c+np.c_[np.cos(t),np.sin(t)]*r
def sector(r,R,a,b):return Polygon(np.vstack((arc(C,r,a,b),arc(C,R,b,a))))
# The fork is open on both sides of the planted wedge in photos 1036–37.
island=Polygon([(72.4,-59.4),(75.7,-52.3),(82.25,-59.08),(78.8,-62.35),(73.9,-62.35)]).buffer(.26)
pocket=Polygon([(-30.5,18.35),(-21.9,18.35),(-21.9,22.95),(-29,22.95),(-30.5,21.5)]).buffer(.12)
# North Tillett walk. The exposed returns drop about 42 cm either side of the glass.
def lowedge(x):return -26.21-.032*(np.asarray(x)-5.15)**2
terrace=np.c_[np.linspace(-2.24,12.53,54),lowedge(np.linspace(-2.24,12.53,54))]
def surfaces():
 # Priority order cuts concentric rings and bands into the same mesh as the paving.
 # Pale joint repairs crossing the signed arcade and south walk, 1043–44 and orthophoto.
 seams=[box(-29.3,24.11,-12.4,24.23),box(-20.1,19.42,-19.96,27.01),box(-15.36,23.3,-15.26,26.7),
  box(26.64,-24.8,26.85,-3.12),box(28.55,-4.5,28.73,8.91)]
 seams.extend(box(23.13,y,29.39,y+.15) for y in [-20.94,-15.6,-11.1,-5.26])
 return [('Inlay',sh.union_all(seams)),('Pale',disk(C,4.03)),('Ring',disk(C,7.40)),('Pale',disk(C,7.93)),
 ('Beds',sector(8.05,11.27,60,128)),('Ring',disk(C,11.31)),
 ('Pale',disk(D,2.38)),('Small',disk(D,6.11)),
 ('Pale',sector(14.55,15.05,50,130)),('Brick',sector(11.,14.55,44,136)),
 ('Concrete',box(19.67,-44.75,34.1,-31.1)),('Concrete',box(33.8,-48.58,40,-42.77)),
 ('Concrete',Polygon([(-28.9,-31.84),(21,-31.84),(21,-27.46),(12.53,-27.46),*terrace[::-1],(-2.24,-27.59),(-25,-27.59),(-25,-26.58),(-28.9,-26.58)])),
 ('Beds',box(-24.6,-28.18,19,-23.6)),
 ('Beds',island),('Concrete',box(72.8,-65.2,86.6,-59.05)),('Beds',pocket),
 ('Concrete',box(-37.3,12.0,-30.48,22.65)),
 ('Walk',box(-36.5,-1.4,-30.48,13)),
 ('Concrete',Polygon([(-37,20),(-37,21),(-29.1,28.9),(-24,27),(-24,24),(-31,21.5),(-31,20)])),
 ('Walk',box(-31,14.56,-18.68,18.4)),('Walk',box(-21.82,17,-18.68,23.02)),('Concrete',box(-29.1,23,29.8,28.15)),
 ('Concrete',box(-29.19,26,-12.22,46.3)),('Concrete',box(17.82,25.9,30.72,31.9)),
 ('Concrete',box(23.15,-1.55,30.94,25.1)),('Concrete',box(24.2,11.22,45.5,17.05)),
 ('Concrete',box(27,-5.74,31.83,.84)),
 ('Walk',path(3.34,(-28.91,-24.01),C)),
 ('Walk',path(3.62,C,(-21.5,15.8),(-21.5,24.5))),('Walk',path(3.66,C,(21.6,21.55),(25,24.7))),
 ('Walk',path(4.2,(5,-3.85),(26,-3.85))),('Brick',path(5.66,(-29.6,-3.45),(-11,-3.7))),
 ('Walk',box(22.6,-27,29.94,-.6)),
 ('Walk',path(6.1,(26.03,-24.54),D,(70.7,-69.2))),
 ('Concrete',box(21,-32.35,30.3,-25.3)),('Concrete',box(30,-44.8,39,-36.6)),
 ('Concrete',box(37,-48.6,44.1,-36.7)),('Concrete',box(39.45,-54.95,44.1,-44)),
 ('Walk',path(4.65,D,(64,-31.45))),
 ('Concrete',path(5.12,(30,-2.5),(85.7,-58.72))),
 ('Concrete',Polygon([(82,-56.5),(84,-52.6),(86,-52.7),(88,-55.1),(87.6,-58.3),(85,-60.1)])),
 ('Concrete',box(82.1,-66.98,99.7,-57.25)),
 ('Concrete',path(4.35,(70,-64.45),(86.8,-64.45))),('Concrete',path(4.38,(96.5,-64.4),(105,-64.4))),
 ('Walk',path(4.22,(78,-51.97),(85,-58.72),(88.2,-61.8))),
 ('Beds',sector(15.05,20,61,120)),('Beds',box(-29.9,-.65,-19,13.5)),
 ('Beds',box(-19,15,10,23)),('Beds',box(14,1,23.18,14)),('Beds',disk([35.6,-21],5.8)),
 ('Beds',disk([19,-11],6.3)),('Beds',disk([75.5,-54],5.7).difference(island.buffer(.05))),
 ('Turf',box(-30,0,23.12,23)),('Turf',box(-18,-24.9,22.55,-6.1))]
doors=[]
for group in ('Classrooms','LowCanopy','QuadsRecess'):
 a,b,d=[r for r in contacts if r['id'].startswith(group+'_')]
 doors.append((group,LineString([a['p'],d['p']]),float(b['H'])))
protected=[Point(r['p']) for r in contacts if r['id'] in ('P103_01','P113_02')]
risers=[-3.83,-3.47,-3.11,13.1,13.46,13.82]
def target(xy,z):
 original=z.copy()
 pts=sh.points(xy)
 x,y=xy.T
 # Recessed bay under Tillett. Allow the approach to drain outward.
 w=np.clip(np.minimum.reduce([(x+28.77)/3.4,(21.61-x)/2.9,(y+33.91)/1.8,(np.where((x>=-2.24)&(x<=12.53),lowedge(x),-27.62)+.62-y)/.60]),0,1)
 low=35.968+.003*np.clip(y+31.56,0,5)
 lift=sum(np.clip((r+.004-x)/.008,0,1) for r in risers[:3])+sum(np.clip((x-r+.004)/.008,0,1) for r in risers[3:])
 z+=w*(low+.139*lift-z)
 # Grade the short concrete turn into the two signed pairs and adjacent metal leaves.
 w=np.clip(np.minimum.reduce([(x-17.92)/1.68,(26-x)/4.62,(y+46.07)/2.89,(-32-y)/2.84]),0,1)
 z+=w*(36.428-.006*np.maximum(x-20.45,0)-z)
 # Class 2 has no sky view under this span. Carry the adjacent walkway through.
 x,y=xy.T
 w=np.clip(np.minimum.reduce([x-82.5,101-x,y+68.,-54-y])/2.,0,1)
 z+=w*(36.818-.006*(x-89)+.002*(y+61)-z)
 # Each modeled jamb and sill line gets a flush landing with a small drainage fall.
 for name,line,h in doors:
  d=sh.distance(pts,line)
  w=np.clip((3.25-d)/2.05,0,1)
  z+=w*(h-.0015-.012*np.maximum(0,d-.17)-z)
 # The table arc is lower than the raised lawn behind it.
 r=np.linalg.norm(xy-C,axis=1)
 w=np.clip((11.46-r)/.56,0,1)*np.clip((-y-2)/2,0,1)
 z+=w*(35.978-.007*np.maximum(0,r-3)+.002*(y+3.8)-z)
 for p in protected:
  z=original+(z-original)*np.clip((sh.distance(pts,p)-.96)/.88,0,1)
 return z
def surface():
 changed,inside=cut();g=ground()
 regions=surfaces()
 lines=[sh.boundary(p) for p in inside]+[area.boundary]+[p.boundary.intersection(area) for k,p in regions]
 for x in [-25.37,-4.9,-2.24,12.53,14.44,18.63,20.44]+[v for r in risers for v in (r-.004,r+.004)]:
  lines.append(LineString([(x,-33.87),(x,-26.)] if x<19 else [(x,-45.95),(x,-25.98)]))
 for y in [-32.18,-31.68,-30,-29.20,-28.03,-27.38]:
  lines.append(LineString([(-27.92,y),(21.43,y)]))
 lines.extend([box(19.6,-43.18,21.38,-34.85).boundary,LineString(terrace+[0,.55])])
 for _,l,_ in doors:
  lines.extend(l.buffer(r,quad_segs=6).boundary for r in [.14,1.2,2.45,3.25])
  lines.append(l)
 for p in protected:lines.extend(p.buffer(r).boundary for r in [.96,1.84])
 # Stitch newly introduced boundary knots back into the neighbouring terrain.
 rim=list(area.exterior.coords[:-1])
 for line in lines[len(inside)+1:]:
  rim.extend(map(tuple,sh.get_coordinates(area.boundary.intersection(line))))
 rim=sorted(set(rim),key=lambda xy:area.exterior.project(Point(xy)))
 changed,_=cut(Polygon(rim))
 pieces=sh.get_parts(sh.polygonize(sh.get_parts(sh.union_all(lines,grid_size=1e-6))))
 q=sh.point_on_surface(pieces)
 keep=sh.covers(area,q)&(sh.area(pieces)>1e-9)
 q=q[keep];pieces=pieces[keep]
 idx=np.full(len(q),'',dtype='U12')
 for k,p in reversed(regions):idx[sh.covers(p,q)]=k
 # Keep GIS paths where no photo or image correction applies.
 j,i=g.tree.query(q,predicate='intersects')
 original=np.full(len(q),'Turf',dtype='U12')
 original[j[np.array(['Walk' in n for n in g.names[i]])]]='Concrete'
 idx[idx=='']=original[idx=='']
 areas={};topfaces=[]
 for k in np.unique(idx):
  tris=sh.get_parts(sh.constrained_delaunay_triangles(pieces[idx==k]))
  t=sh.get_coordinates(tris[sh.area(tris)>1e-9]).reshape(-1,4,2)[:,:3].copy()
  flip=np.linalg.det(t[:,:2]-t[:,2:])<0;t[flip]=t[flip,::-1]
  areas[str(k)]=float(sh.area(sh.polygons(t)).sum())
  xy=t.reshape(-1,2);z=target(xy,xyheight(xy,g))
  surf=np.c_[xy,z].reshape(-1,3,3)
  uv=t/3.62
  if k=='Brick':uv=t/1.728
  if k in ('Ring','Small'):
   d=t-(C if k=='Ring' else D);ang=np.unwrap(np.arctan2(d[:,:,1],d[:,:,0]),axis=1)
   uv=np.stack((ang*(29 if k=='Ring' else 16)/(2*np.pi),np.linalg.norm(d,axis=2)/1.728),-1)
  if k=='Walk':uv=t/4.8
  mesh(str(k),surf,uv);topfaces.append((k,surf))
 print(areas,area.area)
 assert abs(sum(areas.values())-area.area)<.005
 Path('assets/areas.json').write_text(json.dumps(areas,indent=2))
 return changed,audit.Surface(topfaces)
if __name__=='__main__':
 changed,g=surface()
 Path('build/spec.json').write_text(json.dumps(dict(added=additions,changed=changed)))
