from sitebuild import *
import hashlib
out=base/'assets';fn=out/'Livingston.glb'
assert hashlib.sha256(fn.read_bytes()).hexdigest()==json.loads((out/'assembly.json').read_text())['sha256']
g=ground(fn);prior=ground()
parts={};walls=[];results={}
for n,m,t in read(fn,lambda n:n.startswith(('Lucy /','RUL_LSH_', 'RUL_TILLETT_','Tillett / Planting'))):
 if n.startswith(('Lucy /','Tillett /')):parts[n]=t
 else:walls.append(t)
building=np.vstack(walls)
def intersects(a,b):
 # Separating axis theorem. Narrow phase only on overlapping 3D bounds.
 bounds=lambda t: sh.box(*np.hstack((t.min(1)[:,:2],t.max(1)[:,:2])).T)
 tree=sh.STRtree(bounds(b))
 u,v=tree.query(bounds(a))
 mask=(a[u,:,2].min(1)<=b[v,:,2].max(1)) & (a[u,:,2].max(1)>=b[v,:,2].min(1))
 a,b=a[u[mask]],b[v[mask]]
 da,db=[t-np.roll(t,1,axis=1) for t in (a,b)]
 na,nb=[np.cross(d[:,0],d[:,1]) for d in (da,db)]
 axes=[na,nb]+[np.cross(x,y) for x in da.transpose(1,0,2) for y in db.transpose(1,0,2)]
 for d,n in ((da,na),(db,nb)):
  axes.extend(np.cross(n,e) for e in d.transpose(1,0,2))
 ok=np.ones(len(a),bool)
 for axis in axes:
  x,y=[np.einsum('ijk,ik->ij',t,axis) for t in (a,b)]
  ok&=(x.min(1)<=y.max(1))&(y.min(1)<=x.max(1))
 return a[ok]

for name,p in parts.items():
 hits=[]
 for start in range(0,len(p),5000):
  test=intersects(p[start:start+5000],building)
  if len(test):hits.extend(test)
 if hits:print(name,'shell',len(hits),np.min(hits,(0,1)),np.max(hits,(0,1)))
 results[name]=len(hits)
# Check entire path strips rather than individual test points.
paths={
 'Tillett to signed canopy':[(-38.1,-7.2),(-39.1,-3.04),(-34,-3),(-33,15),(-33.5,17.73),(-36.19,17.73)],
 'Tillett to circle':[(-38.1,-7.2),(-39.1,-3.04),(-34,-3),C],
 'West fork':[C,(-18.56,11.38),(-21.28,15.88),(-32,16.3)],
 'Through signed block':[(-21.28,15.88),(-20,19.2),(-20,46.72)],
 'A-Wing':[C,(20,20),(24.28,24.6),(24.28,30.84)],
 'A-Wing to canopy':[(24.28,24.6),(-20,24.6),(-32,24.3),(-32.3,17)],
 'East fork':[C,(24.75,-3.45),(24.75,23.51)],
 'Undercroft':[(24.75,14.4),(43.2,14.4)],
 'Tillett east walk':[(25.8,-27.3),(25.8,-3.4)],
 'Glazed walk and steps':[(-27.25,-28.88),(-6.5,-28.86),(-3.9,-28.69),(-2.11,-28.77),(.2,-28.38),(10.75,-28.36),(12.55,-28.77),(14.35,-28.43),(18.62,-28.3),(22.41,-28.33),(25.8,-26.76)],
 'Glazed door':[(2.04,-28.4),(2.04,-30.36),(1.31,-31.18)],
 'Signed entrance':[(20.66,-40.25),(23.56,-40.25),(24.1,-34.34),(25.8,-26.76)],
 'Small circle to Tillett':[(20.66,-40.25),(23.12,-40.25),(23.4,-42.59),(30,-42.59),(37.61,-42.25),(37.92,-45.6)],
 'Tillett small circle':[(38.2,-45.73),D,(61.86,-33.54)],
 'Circle connection':[(25.8,-24.3),D],
 'Quads diagonal':[(28,-3.48),(31,-3.48),(81,-54.03),(84.1,-56.12),(86.11,-54.73)],
 'Quads link':[(84.1,-56.12),(84.46,-60.64),(94,-61.4),(100,-64.3)],
 'Quads island return':[(70,-64.25),(83.05,-64.43),(86,-61.4)]}
parts['shell']=building
results['paths']={}
blockers={}
for k,t in parts.items():
 t=t[(t[:,:,2].min(1)<39)&(t[:,:,2].max(1)>35.89)]
 blockers[k]=t
for n,p in paths.items():
 l=LineString(p);strip=l.buffer(.56,cap_style='flat')
 j=g.tree.query(strip,predicate='intersects')
 cover=sh.union_all(sh.intersection(g.polys[j],strip))
 miss=strip.area-cover.area
 bad=[k for k in j if g.names[k].endswith(('Turf','Lawn','Beds'))]
 non=sh.intersection(g.polys[bad],strip)
 if sh.area(non).sum()>.001:print(n,'off pavement',sh.area(non).sum().round(2),sh.total_bounds(non).round(3))
 if miss>.001:print(n,'missing',miss)
 xy=sh.get_coordinates(l.segmentize(.05))
 z=xyheight(xy,g)
 ob=0
 for k,t in blockers.items():
  a,b,c,d=strip.bounds
  q=t[(t[:,:,0].max(1)>a)&(t[:,:,0].min(1)<c)&(t[:,:,1].max(1)>b)&(t[:,:,1].min(1)<d)]
  q=q[sh.intersects(sh.polygons(q[:,:,:2]),strip)]
  if len(q):
   ob+=len(q)
   print(n,'intersect',k,len(q),q.min((0,1)).round(2),q.max((0,1)).round(2))
 results['paths'][n]=dict(length=l.length,low=z.min(),high=z.max(),gap_m2=miss,soft_m2=sh.area(non).sum(),blocked=ob,max_rise_5cm_mm=1000*abs(np.diff(z)).max())
xy=sh.get_coordinates(sh.segmentize(area.boundary,.07))
results['rim_mm']=float(1000*np.max(abs(xyheight(xy,g)-xyheight(xy,prior))))
print('rim',results['rim_mm'])
a=points();p=a[(a[:,3]==2)&sh.contains_xy(area,a[:,0],a[:,1]),:3]
j,i=g.tree.query(sh.points(p[:,:2]),predicate='intersects')
mask=np.array([str(n).startswith('Site7 / Lucy') and not str(n).endswith(('Turf','Beds')) for n in g.names[i]])
p=p[np.unique(j[mask])]
dz=abs(xyheight(p[:,:2],g)-p[:,2])*1000
results['airborne']=dict(count=len(p),median_mm=np.median(dz),p90_mm=np.percentile(dz,90))
print(results['airborne'])
for name,l,h in doors:
 v=xyheight(sh.get_coordinates(l.segmentize(.01)),g)
 results[name]=[(h-v.max())*1000,(h-v.min())*1000]
 print(name,results[name])
(out/'checks.json').write_text(json.dumps(results,indent=2))
# Bounds are checks on this reconstruction, not survey tolerances.
assert all(not results[k] for k in parts if k!='shell')
for n,row in results['paths'].items():
 assert abs(row['gap_m2'])<.0001 and row['soft_m2']<.0001 and row['blocked']==0,(n,row)
 assert row['max_rise_5cm_mm']<(142 if 'steps' in n else 12),(n,row)
assert results['rim_mm']<.1 and len(p)>20000
for name,_,_ in doors:assert 0<min(results[name])<=max(results[name])<2.
for file in ['planting.csv','placements.csv']:
 for r in csv.DictReader((out/file).open()):
  z,n=g.sample([float(r[k]) for k in ['U','V']])
  assert abs(z-float(r['base_H']))<.001,(r,z)
  grassy=n.endswith(('Turf','Beds'))
  assert grassy==(file=='planting.csv' or r.get('item')=='deciduous tree'),(r,n)
# Test complete bearing footprints, including the low glazed walk.
feet=[]
for key in [r['id'] for r in contacts if r['feature']=='pier toe']:
 xy=np.array([[float(row[k]) for k in ('E','N')] for row in csv.DictReader((T/'feet.csv').open()) if row['id']==key])
 foot=sh.MultiPoint(sd(xy)).convex_hull
 z=next(float(r['H']) for r in contacts if r['id']==key)
 i=g.tree.query(foot,predicate='intersects')
 clips=sh.intersection(g.polys[i],foot)
 assert abs(sh.union_all(clips).area-foot.area)<.0001
 xyz=xyheight(sh.get_coordinates(clips),g)
 feet.append([key,z,xyz.min(),xyz.max(),round(1000*(xyz.min()-z),2),round(1000*(xyz.max()-z),2)])
 assert xyz.min()>z-.38
assert len(feet)==32
with open(out/'feet.csv','w') as f:
 w=csv.writer(f);w.writerow(['pier','control_H','low_H','high_H','min_above_control_mm','max_above_control_mm']);w.writerows(feet)
print('Verified',len(paths),'paths and',len(feet),'Lucy Stone pier footprints')
