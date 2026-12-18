"""Reopen the published campus, compare the private capture and probe the actual paving."""
from frame import *
import hashlib
from paving import l,r,area
fn=base/'assets/Livingston.glb'
res={}
assets=base/'assets'
digest=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
assert digest(fn)==json.loads((assets/'assembly.json').read_text())['sha256']
res['matched_sources']=[]
for row in csv.DictReader(open(B/'field.csv')):
 if row['use']=='context':continue
 name=row['original']
 assert digest(root/'master-round-6/field-2026-12-17/originals'/name)==row['verified_sha256']
 res['matched_sources'].append(name)
assert len(res['matched_sources'])==6
floor=('Terrain / Fit Lawn','Terrain / Fit WalkSouth','RUL_CARR_F006_Flags','RUL_CARR_F006_Threshold')
sel=lambda n:n in floor or n.startswith(('Site7 / Carr ','Carr / ','RUL_CARR_F006_Piers'))
deck=[];obstacles=[];props={}
for n,m,t in read(fn,sel):
 if n in floor or n.startswith('Site7 / Carr '):deck.append((n,local(t)));continue
 props[n]=t
 a=t[(t[:,:,2].max(1)>35.77)&(t[:,:,2].min(1)<37.72)]
 if len(a):obstacles.append(sh.polygons(a[:,:,:2]))
g=audit.Surface(deck)
obj=sh.STRtree(np.concatenate(obstacles))
def sample(points):
 q=sh.points(points)
 j,i=g.tree.query(q,predicate='intersects')
 h=g.t[i,2,2]+((points[j]-g.t[i,2,:2])*g.slope[i]).sum(1)
 out=np.full(len(points),-np.inf)
 np.maximum.at(out,j,h)
 assert np.isfinite(out).all(),points[~np.isfinite(out)][:5]
 return out
res['peak_grade']={}
for n in np.unique(g.names):
 if n.startswith('Site7 / Carr '):
  res['peak_grade'][n]=round(float(np.max(np.linalg.norm(g.slope[g.names==n],axis=1))),4)
print(res['peak_grade'])
# Stations at <30 mm. Include all four nominal leaves, not a claim about operability.
res['paths']={}
def test(name,q):
 h=sample(q)
 dh=abs(np.diff(h))
 sill=q[:-1,1]<-6.88
 route=sh.LineString(q[q[:,1]>-6.39])  # End clearance test before threshold and applied door markings.
 gap=float(route.distance(obj.geometries[obj.nearest(route)]))
 result=dict(samples=len(q),length_m=round(sh.LineString(q).length,3),clear_to_nearest_prop_or_pier_m=round(gap,3),
  max_interval_mm=round(float(1000*dh.max()),2),max_away_from_sill_mm=round(float(1000*dh[~sill].max()),2))
 print(name,result)
 assert np.max(np.linalg.norm(np.diff(q,axis=0),axis=1))<.030
 assert dh.max()<.019 and dh[~sill].max()<.005 and gap>.43
 res['paths'][name]=result
 return [[name,i,*row,*e,h0] for i,(row,e,h0) in enumerate(zip(q,en(q),h))]
rows=[]
for i in range(4):
 y=np.linspace(10.86,-6.99,1040)
 x=8.7025+i*.985
 q=np.clip(y,-.181,10.8)
 dx=((r(q)+l(q))-(r(-.181)+l(-.181)))/2
 pts=np.c_[x+dx,y]
 rows+=test('leaf_'+str(i+1),pts)
 assert abs(rows[-1][-1]-35.666)<.0001
for i,y in enumerate([-2.5,-3.4,-4.2]):
 x=np.linspace(-4.18,50.23,2180)
 rows+=test('through_'+str(i+1),np.c_[x,x*0+y])
with open(assets/'paths.csv','w') as f:
 out=csv.writer(f);out.writerow(['route','station','S','D','E','N','H'])
 for v in rows:out.writerow(v[:2]+list(np.round(v[2:],6)))
# Check support corners and contact heights against the actual exported triangles.
checks=[]
for row in csv.DictReader(open(assets/'placements.csv')):
 x,y,h,a=map(float,[row[k] for k in ('S','D','base_H','rotation_rad')])
 item=row['item']
 if item=='bank markings':continue
 pts=[(x,y)];bottom=h
 if item=='24/7 pickup lockers':
  pts=[(x+i*.322,y+j*1.0235) for i in [-1,1] for j in [-1,1]];bottom-=.067
  assert abs(min(sample(np.array(pts[:1])))-h)<.001
 elif item=='bench':pts=[(x+i*.705,y+j*.16) for i in [-1,1] for j in [-1,1]];bottom-=.014
 elif item=='pole light':bottom-=.034
 elif item=='seated sculpture study':
  pts=[(x+np.cos(t)*1.025,y+np.sin(t)*1.025) for t in np.arange(48)*np.pi/24];bottom-=.109
 elif item=='round cafe table':
  pts=[(x+i*.30,y+j*.30) for i in [-1,1] for j in [-1,1]];bottom-=.003
 elif item=='arcade chair':
  pts=[(x+i*.213*np.cos(a)-j*.209*np.sin(a),y+i*.213*np.sin(a)+j*.209*np.cos(a)) for i in [-1,1] for j in [-1,1]];bottom-=.004
 elif item=='blue library return' or item=='red dispenser':bottom-=.004
 else:continue
 z=sample(np.array(pts))
 delta=max(bottom-z)
 checks.append([item,x,y,len(z),round(float(delta*1e3),2)])
 if delta>.001:print('check',checks[-1])
assert max(c[-1] for c in checks)<=1
res['supports']=checks
# Check the low portion of each individual plant against the paved surfaces.
planting=[]
for row in csv.DictReader(open(assets/'placements.csv')):
 if row['group']!='Planting':continue
 xy=[float(row[k]) for k in ('S','D')]
 z,n=g.sample(xy)
 assert n.endswith(('Lawn','Turf','Soil')) and abs(z-float(row['base_H']))<.001,(row,n,z)
 planting.append(n)
assert len(planting)==46
res['planting']=dict(count=len(planting))
v=props['Carr / Planting'].reshape(-1,3)
p=v[v[:,2]<37.8]
i,j=g.tree.query(sh.points(p[:,:2]),predicate='intersects')
h=g.t[j,2,2]+((p[i,:2]-g.t[j,2,:2])*g.slope[j]).sum(1)
paved=~np.isin(g.names[j],['Terrain / Fit Lawn','Site7 / Carr Turf','Site7 / Carr Soil'])
over=p[i[paved & (p[i,2]-h<2.05)]]
res['planting']['low_vertices_over_paths']=len(over)
assert len(over)==0,over[:4]
# Triangle area weighting reduces the influence of nonuniform phone meshing.
p,ix=scan();a=p[ix]
v=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]);A=np.linalg.norm(v,axis=1)/2
x,y,h=a.mean(1).T
keep=(abs(v[:,2])>1.9*A)&(abs(h-35.65)<.23)
res['scan']={'points':len(p),'faces':len(ix)}
def residual(tag,q,z,w):
 diff=(sample(q)-z)*1000
 def quant(v,f):
  i=np.argsort(v);c=np.cumsum(w[i]);return round(float(v[i][np.searchsorted(c,c[-1]*f)]),2)
 out={'n':len(w),'projected_m2':round(float(w.sum()),3),'signed_median_mm':quant(diff,.5),'abs_median_mm':quant(abs(diff),.5),'abs_p90_mm':quant(abs(diff),.9)}
 print(tag,out)
 return out
for tag,mask in [('covered',(x>.47)&(x<W-.47)&(y> -6.91)&(y<-.18)),('Tillett',(x<.47)&(y> -6.50)&(y<-.34)),('Dining',(x>W-.47)&(y> -6.37)&(y<.56)),('front path',(x>8)&(x<12.5)&(y>=-.18))]:
 j=keep&mask
 if j.any():res['scan'][tag]=residual(tag,np.c_[x[j],y[j]],h[j],abs(v[j,2])/2)
res['airborne_ground']={}
x,y,h,k=lidar().T
for tag,mask in [('Tillett',(x<-.95)&(x> -5.55)&(y>-6.5)&(y<-.34)),('Dining',(x>43.4)&(x<50.2)&(y>-6.37)&(y<.56)),('front path',(y>1.5)&(y<10.8)&(x>l(y))&(x<r(y)))]:
 j=(k==2)&mask
 if j.any():
  z=residual(tag,np.c_[x[j],y[j]],h[j],np.ones(j.sum()))
  del z['projected_m2'];res['airborne_ground'][tag]=z
(assets/'site-checks.json').write_text(json.dumps(res,indent=2))
