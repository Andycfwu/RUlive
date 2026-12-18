from sitebuild import *
import hashlib
out=base/'assets';fn=out/'Livingston.glb'
assert hashlib.sha256(fn.read_bytes()).hexdigest()==json.loads((out/'assembly.json').read_text())['sha256']
g=ground(fn);prior=ground()
parts={};walls=[];results={}
for n,m,t in read(fn,lambda n:n.startswith(('Courts /','RUL_A_', 'RUL_B_', 'RUL_C_'))):
 if n.startswith('Courts /'):parts[n]=t
 else:walls.append(t)
building=np.vstack(walls);building=building[building[:,:,2].min(1)<46]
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
routes={
 'A rear SW':[(-134,-92.36),(-106.5,-92.36),(-105,-92.36),(-104.14,-93),(-104.14,-59.70),(-112.58,-59.70),(-112.58,-58.44)],
 'A rear NE':[(-132.2,-72.63),(-107.5,-72.65),(-106.5,-73.65),(-104.14,-73.65)],
 'A shops':[(-112.58,-58.44),(-112.58,-9.86),(-83.96,-9.86)],
 'A to B':[(-83.96,-5.02),(-83.96,-10.56),(-53,-10.56),(-48,-11.6),(-29,-11.6),(-26,-10.56),(-19.3,-10.56)],
 'B portal':[(-19.3,-14.91),(-19.3,11),(-18.81,14),(-18.81,31),(-19.3,33.36),(-19.3,38.78)],
 'B courtyard to C courtyard':[(-19.3,33.36),(-11,32.73),(5,32.73),(13,33.36),(34,33.36),(56,33.36),(82.87,33.36),(105,33.36),(155.36,33.36)],
 'B parking':[(-17.9,55.02),(-17.9,61.39)],
 'C portal':[(155.37,-14.98),(155.37,38.94)],
 'C parking':[(155.35,55.07),(155.35,61.39)],
 'B and C rear walk':[(-17.9,61.39),(57,61.39),(61,60.97),(79,60.97),(83,61.39),(155.35,61.39)],
 'Front walk B to garden':[(-19.3,-14.91),(56.75,-14.91),(56.75,21.3),(55.98,22.3),(55.98,24.63),(58.13,26.63),(58.13,33.36)],
 'B garden to parking':[(56.38,33.36),(56.38,61.39)],
 'C garden to parking':[(80.11,33.36),(80.11,36.81),(81.77,39.31),(81.77,61.39)],
 'Garden to C front':[(81.77,33.36),(81.77,-14.98),(155.37,-14.98)]}
routes.update({
 'A diner':[(-112.72,-92.36),(-112.72,-107),(-114.05,-107)],
 'A HOJA':[(-112.58,-58.37),(-114.04,-58.37)],
 'A N06':[(-112.58,-22.23),(-114.04,-22.23)],
 'A N07':[(-112.58,-13.87),(-114.04,-13.87)],
 'A N08':[(-112.58,-9.86),(-112.58,-7.42),(-114.04,-7.42)],
 'A R02':[(-109.21,-9.86),(-109.21,-5.17)],
 'A R03':[(-101.49,-9.86),(-101.49,-5.17)],
 'B Cinema':[(-19.3,-10.56),(-8.65,-10.56),(-8.65,-5.43)],
 'B Starbucks':[(-45.86,-11.6),(-45.86,-5.46)],
 'B 16 Handles':[(-26,-10.56),(-26,-6.63),(-28,-6.37),(-29.33,-5.83),(-32.67,-5.83),(-32.67,-5.46)]})
# In the viewer, stone walls, benches and foliage should not be treated as paving.
blocks=[]
for n,m,t in read(fn,lambda n:n.startswith(('Courts /','Trees / Trunks','Furniture /','Terrain / B terrace walls','Terrain / C terrace walls','Bridge / Balustrade','Commons /'))):
 if n.startswith('Commons /') and audit.terrain(n):continue
 t=local(t)
 if n.startswith('Courts / B entrances'):t=t[t[:,:,2].max(1)>35.1]
 if len(t):blocks.append((n,t))
blocks.append(('shell',building))
paths={}
with open('assets/routes.csv','w') as stream:
 w=csv.writer(stream);w.writerow(['route','station','U','V','E','N','height'])
 for k,route in routes.items():
  l=LineString(route);strip=l.buffer(.545,cap_style='flat')
  j=g.tree.query(strip,predicate='intersects')
  clips=sh.intersection(g.polys[j],strip)
  bad=[i for i,n in enumerate(g.names[j]) if n.endswith(('lawns','Lawn','Beds','Borders','Terrace grass','Unclassified ground','Datum','Lot aprons'))]
  paved=sh.union_all(np.delete(clips,bad))
  missed=strip.difference(paved.buffer(.0001))
  if missed.area>.001:print('gap',k,round(missed.area,3),np.round(missed.bounds,3),set(g.names[j[bad]]))
  xy=sh.get_coordinates(l.segmentize(.045));z=xyheight(xy,g)
  dz=abs(np.diff(z))
  if dz.max()>.03:print('step',k,np.round(xy[np.argmax(dz)],3),dz.max())
  hits=0
  for name,t in blocks:
   a,b,c,d=strip.bounds
   q=t[(t[:,:,0].max(1)>a)&(t[:,:,0].min(1)<c)&(t[:,:,1].max(1)>b)&(t[:,:,1].min(1)<d)&(t[:,:,2].min(1)<z.max()+2.1)&(t[:,:,2].max(1)>z.min()+.035)]
   if not len(q):continue
   q=q[sh.intersects(sh.polygons(q[:,:,:2]),strip)]
   if not len(q):continue
   ix=cKDTree(xy).query(q[:,:,:2].mean(1))[1]
   q=q[(q[:,:,2].min(1)<z[ix]+2.04)&(q[:,:,2].max(1)>z[ix]+.045)]
   if len(q):print('hit',k,name,len(q),q.min((0,1)).round(2),q.max((0,1)).round(2));hits+=len(q)
  paths[k]=dict(length=l.length,high=z.max(),low=z.min(),gap_m2=missed.area,obstacles=hits,max_change_mm=dz.max()*1000)
  ds=np.r_[0,np.cumsum(np.linalg.norm(np.diff(xy,axis=0),axis=1))]
  for r in np.c_[ds,xy,en(xy),z].round(5):w.writerow([k,*r])
assert all(v==0 for v in results.values()),results
assert all(r['gap_m2']<1e-6 and not r['obstacles'] and r['max_change_mm']<30 for r in paths.values()),paths
results['paths']=paths
# Reproject the logged fixture feet onto the finished export. The drain must
# follow the surface of the upper slab, never the buried soil below it.
placements=list(csv.DictReader(open(out/'placements.csv')))
foot=np.array([[r['U'],r['V'],r['base_H']] for r in placements],float)
error=np.max(abs(xyheight(foot[:,:2],g)-foot[:,2]))
assert error<.001
results['fixture_bases']=dict(count=len(foot),max_error_mm=1000*error)
# Use B's own outward test line, then the actual underside faces on both
# C door rails. Negative values mean the rail is set slightly into paving.
def compare(name,q,z):
 now=(z-xyheight(q,g))*1000;old=(z-xyheight(q,prior))*1000
 assert max(abs(now-old))<1,(name,now.min(),now.max(),max(abs(now-old)))
 results[name]=dict(count=len(now),min_mm=now.min(),max_mm=now.max(),change_mm=max(abs(now-old)))
for kind,e in json.loads((root/'modeling/apartments-b/round-5/geometry.json').read_text())['elevations'].items():
 park=kind=='Parking'
 for d in [dict(u=e['origin'],width=3.48,bottom=e['main']['lip'])]+e['service']:
  x=d['u']+np.linspace(-.49,.49,65)*d['width']
  y=(54.659341+(x-1.624255)*np.where(x<1.624255,.026298/47.119004,.043447/23.734382)+.136 if park
     else 39.206113-(x+19.327549)*.001749-.136)
  compare('B '+kind+' '+str(d['u']),np.c_[x,y],d['bottom'])
for n,m,t in read(fn,lambda n:n in ('RUL_C_Parking','RUL_C_Courtyard')):
 z=37.324 if n.endswith('Courtyard') else 37.258
 a=t[(abs(t[:,:,2]-z)<.00001).all(1)]
 if not len(a):continue
 assert len(a)==2
 weights=np.array([[i,j,40-i-j] for i in range(41) for j in range(41-i)])/40.
 compare(n,(weights@a[:,:,:2]).reshape(-1,2),z)
assert all(k in results for k in ('RUL_C_Parking','RUL_C_Courtyard'))

for k in ['street','garden']:
 xy=np.array([[float(r['cross_station']),9.95] if k=='street' else [98.08,float(r['cross_station'])] for r in csv.DictReader(open('../modeling/apartments-c/round-4/host-edges.csv')) if r['cut'].startswith(k)])
 diff=lambda surf:np.array([[surf.sample(q+([0,o] if k=='street' else [o,0]))[0] for o in [-.01,0,.01]] for q in xy])
 a=diff(g);b=diff(prior)
 assert np.isfinite(a).all() and np.max(abs(a[:,0]-a[:,2]))<.001
 results[k]=dict(samples=len(a),before_mm=np.max(abs(b[:,0]-b[:,2]))*1000,after_mm=np.max(abs(a[:,0]-a[:,2]))*1000)
Path('assets/paths.json').write_text(json.dumps(results,indent=1))
