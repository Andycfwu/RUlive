"""Check final assembled triangles in U,V,NAVD88 metres."""
from sitebuild import *
import hashlib
out=base/'assets';fn=out/'Livingston.glb'
assert hashlib.sha256(fn.read_bytes()).hexdigest()==json.loads((out/'assembly.json').read_text())['sha256']
g=ground(fn);prior=ground()
parts={};footprints={};results={}
for n,m,t in read(fn,lambda n:n.startswith(('RUL_TILLETT_', 'Tillett / '))):
 if n.startswith('Tillett / '):parts[n]=t;continue
 parts.setdefault('building',[]).append(t)
 if n.endswith(('F024Base','TrialPosts','WalkPosts','Plaque53')):
  for h in [36.21,36.409]:
   a=t[np.all(abs(t[:,:,2]-h)<.0001,1)]
   if not len(a):continue
   for poly in sh.get_parts(sh.union_all(sh.polygons(a[:,:,:2]))):
    x,y=poly.centroid.coords[0]
    if poly.area>.08 and x<=16 and y>=-23:
     footprints[(round(x,2),round(y,2))]=(n,h,poly)
building=np.vstack(parts.pop('building'))
def clipped(site,p):
 i=site.tree.query(p,predicate='intersects')
 xy,idx=sh.get_coordinates(sh.intersection(site.polys[i],p),return_index=True)
 k=i[idx];z=site.t[k,2,2]+((xy-site.t[k,2,:2])*site.slope[k]).sum(1)
 return np.min(z),np.max(z),len(xy)
rows=[]
for (x,y),(n,h,p) in sorted(footprints.items()):
 lo,hi,count=clipped(g,p)
 if x<-10:
  infill=parts['Tillett / N3 provisional infill']
  assert infill[:,:,2].min()<lo and abs(infill[:,:,2].max()-h)<.00001
  assert sh.hausdorff_distance(sh.MultiPoint(infill[:,:,:2].reshape(-1,2)).convex_hull,p)<.00005
 if y==-1.19:assert hi-h<.211 and lo>h
 if 'Plaque53' in n:assert 0<h-hi and h-lo<.005
 rows.append([n,x,y,h,lo,hi,round((lo-h)*1000,2),round((hi-h)*1000,2),count])
print('contacts',len(rows),[a[1:3]+a[-3:-1] for a in rows if a[1]<0 or a[2]==-1.19 or 'Plaque53' in a[0]])
assert len([a for a in rows if a[2]==-1.19])==5 and any(a[1]<-10 for a in rows)
with open(out/'contacts.csv','w') as f:
 w=csv.writer(f);w.writerow('node U V base_H ground_min_H ground_max_H min_burial_mm max_burial_mm clipped_vertices'.split());w.writerows(rows)
corridors={'Carr':sh.box(-3,-9.88,12.89,-7.51),'Lucy Stone':sh.box(11.25,-8.78,12.89,0),'53 Avenue E':sh.box(11.25,-12.12,12.89,-8.4)}
for name,p in corridors.items():
 i=g.tree.query(p,predicate='intersects')
 assert all('Concrete' in n or 'Walk' in n for n in g.names[i])
 cover=sh.union_all(sh.intersection(g.polys[i],p))
 assert p.area-cover.area<.0005
 lo,hi,count=clipped(g,p)
 t=building[sh.intersects(sh.polygons(building[:,:,:2]),p)]
 ceiling=t[t[:,:,2].min(1)>=39.64][:,:,2].min()
 obs=t[(t[:,:,2].min(1)<39.64)&(t[:,:,2].max(1)>36.30)]
 assert len(obs)==0 and ceiling-hi>3.2
 results[name]=dict(coverage=cover.area,low=lo,high=hi,clearance=ceiling-hi)
print(results)
for u in np.arange(23.5,46.51,.25):
 assert g.sample([u,-8.78])[1]=='Terrain / Fit Lawn'
xy=sh.get_coordinates(sh.segmentize(area.boundary,.03))
results['rim_mm']=float(1000*np.max(abs(xyheight(xy,g)-xyheight(xy,prior))))
profiles={}
for offset in [-2,-1,0,1,2]:
 v=np.linspace(0.,10.65,508)
 xy=np.c_[axis(v)+offset,v]
 z=xyheight(xy,g)
 profiles[str(offset)]=[z[0],z[-1],z.max(),z[0]-z[-1],abs(np.diff(z)).max()]
assert .07<profiles['0'][3]<.11
print('rim',results['rim_mm'],'profile',profiles['0'])
results['profiles']=profiles
p=points();x,y,h=p.T
q=p[(y>0)&(y<10.65)&(abs(x-axis(y))<2.50)]
dz=abs(xyheight(q[:,:2],g)-q[:,2])*1000
results['airborne']={'samples':len(q),'median_abs_mm':np.median(dz),'p90_abs_mm':np.percentile(dz,90)}
print(results['airborne'])
for r in csv.DictReader(open(out/'planting.csv')):
 z,n=g.sample([float(r[k]) for k in ['U','V']])
 assert n.endswith(('Beds','Turf','Lawn')) and abs(z-float(r['H']))<.001,(r,n,z)
q=parts['Tillett / Planting'].reshape(-1,3);q=q[q[:,2]<39.6]
a,b=g.tree.query(sh.points(q[:,:2]),predicate='intersects')
for name in set(g.names[b]):
 i,j=a[g.names[b]==name],b[g.names[b]==name]
 z=g.t[j,2,2]+((q[i,:2]-g.t[j,2,:2])*g.slope[j]).sum(1)
 p=q[i][q[i,2]-z<2.1]
 assert not len(p) or name.endswith(('Beds','Turf','Lawn')), (name,len(p))
assert results['rim_mm']<.1 and max(v[-1] for v in profiles.values())<.003
# Same triangle test as the Carr approach.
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

plant=parts['Tillett / Planting']
wall=building[building[:,:,1].max(1)>=plant[:,:,1].min()-.01]
hits=0
for i in range(0,len(plant),10000):
 hits+=len(intersects(plant[i:i+10000],wall))
results['plant_building_intersections']=hits
assert hits==0,hits
(out/'checks.json').write_text(json.dumps(results,indent=2))
