"""All fit and traversal checks use the serialized campus, not the design arrays."""
from frame import *
import shapely as sh
from pathlib import Path
import importlib.util
from scipy.spatial import cKDTree
a=importlib.util.spec_from_file_location('combined',root/'campus-map/tools/audit.py')
C=importlib.util.module_from_spec(a);a.loader.exec_module(C);os.chdir(base)
file=base/'assets/Livingston.glb'
def cuts(path):
 for n,m,t in read(path,lambda n:n.startswith(('Terrain / South','RUL_BECK','Site7 / Beck','Site7 / beck Concrete','Beck /','Trees /'))):
  t=t[((t.max(1)>[4,-32,33])&(t.min(1)<[21,14,40])).all(1)]
  if len(t):yield n,m,t
allparts=list(cuts(file))
def iswalk(n):return n.startswith(('Terrain / South','Site7 / Beck','Site7 / beck Concrete'))
ground=[(n,t) for n,m,t in allparts if iswalk(n)]
before=C.Surface([(n,t) for n,m,t in cuts(source) if iswalk(n)])
after=C.Surface(ground)
results={};rows=[]
def route(k,P,steps=False):
 samples=[]
 for a,b in zip(P,P[1:]):
  for q in np.linspace(a,b,1+round(np.linalg.norm(np.subtract(a,b))/.025)):
   z,n=after.sample(q);assert np.isfinite(z),(k,q)
   samples.append([*q,z]);rows.append([k,*q,*en(q),z,n])
 vals=np.array(samples);jumps=np.abs(np.diff(vals[:,2]))
 results[k]=[len(samples),round(jumps.max()*1000,2),int(sum(jumps>.11))]
 assert sum(jumps>.11)==(8 if steps else 0),results[k]
 assert max(jumps[jumps<=.11])<.006 and max(jumps)<.16,(k,max(jumps[jumps<=.11]))
 # Test a 0.50 m wide corridor up to 2.06 m above grade at 0.15 m intervals.
 # The exit isn't an open interior. Start this test outside the frame.
 wall=np.vstack([t for n,m,t in allparts if not iswalk(n) and not n.endswith(('Joint','Riser'))])
 mn=wall.min(1);mx=wall.max(1)
 for x,y,h in vals[::6]:
  if y<.33:continue
  hit=(mx[:,0]>x-.25)&(mn[:,0]<x+.25)&(mx[:,1]>y-.25)&(mn[:,1]<y+.25)&(mn[:,2]<h+2.06)&(mx[:,2]>h+.22)
  if hit.any():
   for tri in wall[hit]:
    q=list(tri)
    for level,sign in [(h+.22,-1),(h+2.06,1)]:
     poly=[]
     for i,v in enumerate(q):
      u=q[i-1]
      if (sign*(u[2]-level)>0)!=(sign*(v[2]-level)>0):
       poly.append(v+(u-v)*((level-v[2])/(u[2]-v[2])))
      if sign*(v[2]-level)<=0:poly.append(v)
     q=poly
    if not q:continue
    shape=sh.convex_hull(sh.MultiPoint(np.array(q)[:,:2]))
    assert sh.distance(sh.Point(x,y),shape)>.25,(k,x,y,h,tri)
for i,y in enumerate([.44,1.27,2.05]):
 route('Stair '+str(i+1),[(8.445,0),(8.445,y),(18.97,y)],True)
for i,q in enumerate([-.23,0,.23]):
 route('Ramp '+str(i+1),[(8.445,0),(8.445,1.5),(9.67+q,1.5),(9.67+q,11.12+q),(11.20-q,11.12+q),(11.20-q,3.64-q),(16.64+q,3.64-q),(16.64+q,1.44),(18.97,1.44)])
with open('assets/routes.csv','w') as f:
 wr=csv.writer(f);wr.writerow(['route','S','D','E','N','H','surface']);wr.writerows(rows)
ties=list(csv.DictReader((B/'ties.csv').open()));checks=[]
for r in ties:
 if not r['H'] or r['control'] in ['walk axial','sill']:continue
 q=sd([float(r['E']),float(r['N'])]);name=r['control']
 if int(r['face']) not in [0,19]:continue
 a=after.sample(q)[0];b=before.sample(q)[0]
 checks.append([name,*q,float(r['H']),b,a,round((a-float(r['H']))*1000,2)])
with open('assets/controls.csv','w') as f:
 wr=csv.writer(f);wr.writerow(['control','S','D','ref_H','previous_H','new_H','new_minus_ref_mm']);wr.writerows(checks)
for name in ['seat','low seat','step','bottom','out','back']:
 q=np.array([a[-1] for a in checks if a[0].startswith(name)])
 results[name]=[len(q),min(q),max(q)]
print(results)
assert max(abs(i[-1]) for i in checks if i[0] in ('seat','low seat'))<.1
assert max(abs(i[-1]) for i in checks if i[0].startswith('step'))<12
# Use broad surface interiors to suppress spill from nosings, rails and brick walls.
def sample(p,k):
 x,y,z=p[:,:3].T
 s=(x>10.7)&(x<13.32)&(y>.22)&(y<2.37)
 a=(x>7.6)&(x<10.37)&(y>.28)&(y<2.35)
 l=(x>9.17)&(x<10.16)&(y>2.75)&(y<10.35)
 h=(x>10.73)&(x<11.64)&(y>4.55)&(y<10.35)
 t=(x>9.14)&(x<11.69)&(y>10.68)&(y<11.72)
 u=(x>10.75)&(x<17.23)&(y>3.15)&(y<4.2)
 # Compare the tread interiors too. Use the exported riser positions, trim
 # 60 mm from both ends and avoid intersections with the two side walls.
 edges=np.sort(np.concatenate([tri[:,:,0].mean(1) for n,m,tri in allparts if n=='Beck / Riser']))[::2]
 assert len(edges)==8
 tops=s & (x>edges[0]+.06) & (x<13.26) & (abs(x[:,None]-edges).min(1)>.06)
 for tag,m in [('stairs',s),('tread interiors',tops),('apron',a),('lower',l),('return',h),('turn',t),('connector',u)]:
  pts=p[m & (z>33.7)&(z<35.55),:3]
  delta=np.array([after.sample(pt[:2])[0]-pt[2] for pt in pts])
  if not len(delta):continue
  results[k+' '+tag]=[len(pts),*np.round(np.percentile(abs(delta)*1000,[50,90]),1).tolist()]
  print(k,tag,results[k+' '+tag])
sample(scan()[0],'phone');sample(lidar(),'H8D8')
# The approach must be a single continuous paving footprint, including the turn.
P=sh.union_all(after.polys)
for name,vs in [('Stair',(7.45,.04,17.42,2.49)),('Lower run',(8.94,2.48,10.42,11.93)),('Upper run',(10.47,2.95,11.92,11.93)),('Head',(10.47,2.95,17.42,4.41)),('Exit',(15.88,.02,17.42,4.41)),('Turn',(8.94,10.4,11.92,11.94))]:
 gap=sh.box(*vs).difference(P).area;assert gap<.0001,(name,gap)
g=sh.box(7.43,.025,17.41,2.49).union(sh.box(8.93,2.53,10.42,11.93)).union(sh.box(10.46,2.95,11.91,11.93)).union(sh.box(11.91,2.95,17.42,4.41))
prior=sh.union_all([a for a,n in zip(after.polys,after.names) if n.startswith('Terrain') or n.endswith('Turf')])
assert g.intersection(prior).area==0
results['oldSurfaceOverlap_m2']=g.intersection(prior).area
results['cutVerified_m2']=round(g.area,3)
Path('assets/checks.json').write_text(json.dumps(results,indent=2))
