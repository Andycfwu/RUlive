from sitebuild import *
import hashlib
out=base/'assets';fn=out/'Livingston.glb'
assert hashlib.sha256(fn.read_bytes()).hexdigest()==json.loads((out/'assembly.json').read_text())['sha256']
g=ground(fn);prior=ground()
parts={};walls=[];results={}
for n,m,t in read(fn,lambda n:n.startswith(('Rock /','RUL_RBS_', 'RUL_BECK_'))):
 if n.startswith('Rock /'):parts[n]=t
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
 'Beck side SW':[(79.79,15.1),(83.88,15.1),(83.88,46.64),(96.16,46.64),(96.16,56.93)],
 'Beck side NE':[(79.79,18.85),(83.88,18.85)],
 'West lobby':[(17.96,44.63),(17.96,27.31),(54.62,27.31)],
 'East lobby':[(22.64,44.63),(22.64,27.31)],
 'Crossing to Beck':[(54.62,27.31),(54.62,46.64),(96.16,46.64),(96.16,56.93)],
 'To ramp':[(96.16,54.35),(93.73,54.35)],
 'North walk':[(54.62,46.64),(54.62,78.37),(108,77.64),(117.62,77.64),(118.16,78.94),(123.25,78.94),(123.25,76.82)],
 'Street':[(38.18,27.31),(38.18,75.9)],
 'Roundabout':[(55,-2.45),(56.26,7.7),(56.26,27.31)]}
parts['shell']=building
for n,m,t in read(fn,lambda n:n.startswith(('Trees /','Beck / Rail','Beck / Brick','Site7 / beck Furnishings','Site7 / beck Planting'))):
 parts[n]=local(t)
results['paths']={}
blockers={}
for k,t in parts.items():
 if k=='Rock / Crossing':t=t[t[:,:,2].max(1)>36.45]
 t=t[(t[:,:,2].min(1)<39.48)&(t[:,:,2].max(1)>34.89)]
 blockers[k]=t
for n,p in paths.items():
 l=LineString(p);strip=l.buffer(.56,cap_style='flat')
 j=g.tree.query(strip,predicate='intersects')
 cover=sh.union_all(sh.intersection(g.polys[j],strip))
 miss=strip.area-cover.area
 bad=[k for k in j if g.names[k].endswith(('Turf','Lawn','Lawns','Beds','Pebbles'))]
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

area=box(-10,-20,98,95)
a=points();p=a[(a[:,3]==2)&sh.contains_xy(area,a[:,0],a[:,1]),:3]
j,i=g.tree.query(sh.points(p[:,:2]),predicate='intersects')
mask=np.array([str(n).startswith('Site7 / Rock') and not str(n).endswith(('Turf','Beds','Pebbles','Grate')) for n in g.names[i]])
p=p[np.unique(j[mask])]
dz=abs(xyheight(p[:,:2],g)-p[:,2])*1000
results['airborne']=dict(count=len(p),median_mm=np.median(dz),p90_mm=np.percentile(dz,90))
print(results['airborne'])
for k,v in results['paths'].items():
 print(k,round(v['length'],2),round(v['low'],3),round(v['high'],3),round(v['max_rise_5cm_mm'],1))
with open('assets/entrances.csv','w') as f:
 w=csv.writer(f);w.writerow(['group','point','E','N','trial_H','map_H','surface'])
 for r in contacts:
  h,n=g.sample(r['p']);w.writerow([r['group'],r['point'],r['E'],r['N'],r['H'],round(h,6),n])
  assert abs(h-float(r['H']))<.00001
train,held=relief.samples()
stats={}
for k,host in [('previous',prior),('new',g)]:
 err=1000*abs(xyheight(held[:,:2],host)-held[:,2])
 stats[k]=dict(median_mm=np.median(err),p90_mm=np.percentile(err,90))
print('Bed',stats)
results['bed']=dict(training=len(train),withheld=len(held),**stats)
routes=list(csv.DictReader(open('../master-round-7-beck/assets/routes.csv')))
q=sd(np.array([[r['E'],r['N']] for r in routes],float))
z=xyheight(q,g);old=xyheight(q,prior)
results['Beck']=dict(probes=len(z),change_mm=np.max(abs(z-old))*1000)
print(results['Beck'])
assert results['Beck']['change_mm']<.01
assert all(results[name]==0 for name in results if name.startswith('Rock /'))
assert all(r['gap_m2']<.001 and r['soft_m2']<.001 and not r['blocked'] for r in results['paths'].values())
assert stats['new']['p90_mm']<stats['previous']['p90_mm']
Path('assets/paths.json').write_text(json.dumps(results,indent=1))
with open('assets/routes.csv','w') as f:
 w=csv.writer(f);w.writerow(['route','distance_m','E','N','H'])
 for key,route in paths.items():
  line=LineString(route).segmentize(.2)
  xy=sh.get_coordinates(line)
  d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(xy,axis=0),axis=1))]
  w.writerows([key,*a] for a in np.c_[d,en(xy),xyheight(xy,g)].round(5))
