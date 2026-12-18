from intersect import *
from controls import *
from collections import Counter
from io import BytesIO
import sys
sys.path.insert(0,'bridge')
from build import limits,p
def inspect(path,prefix):
 raw=Path(path).read_bytes()
 d=json.loads(raw[20:20+struct.unpack_from('<I',raw,12)[0]])
 assert d['scenes']==[{'nodes':[0]}] and d['nodes'][0]['name']==prefix
 assert not any(set(node)&{'matrix','scale','translation','rotation'} for node in d['nodes'])
 assert not any(k in d for k in ('cameras','animations','extensions','skins'))
 assert all(n['name'].startswith(prefix+'_') for n in d['materials']+d['meshes']+d['nodes'][1:])
 assert not any('uri' in v for v in d['buffers']+d['images'])
 sizes=[];start=28+struct.unpack_from('<I',raw,12)[0]
 for im in d['images']:
  v=d['bufferViews'][im['bufferView']];a=start+v['byteOffset']
  pic=Image.open(BytesIO(raw[a:a+v['byteLength']]));sizes.append(pic.size);pic.verify()
 assert max(max(s) for s in sizes)<=2048
 bad=0;count=0;err=0
 for name,att,idx in glb(Path(path),lambda s:True):
  assert all(np.isfinite(v).all() for v in att.values())
  a,b,c=att['POSITION'][idx].transpose(1,0,2)
  n=att['NORMAL'];norm=np.cross(b-a,c-a);test=(norm*n[idx[:,0]]).sum(1)
  if (test<=0).any():print('bad',name,(test<=0).sum())
  bad+=np.sum(test<=0);count+=len(a)
  err=max(err,abs(np.linalg.norm(n,axis=1)-1).max())
  if 'TANGENT' in att:
   t=att['TANGENT'];assert np.all(t[:,3]==-1)
   err=max(err,np.max(abs(np.sum(t[:,:3]*n,axis=1))),np.max(abs(np.linalg.norm(t[:,:3],axis=1)-1)))
 print(prefix,len(raw),count,'triangles',len(d['materials']),'materials',Counter(sizes),'unit/orthogonality',err,'bad',bad,hashlib.sha256(raw).hexdigest())
 assert bad==0 and err<1e-5 and count<100000 and len(raw)<10485760
 tri,n=whole(path)
 print('UVH',tri.min((0,1)),tri.max((0,1)))
 return tri,n
H,hn=inspect('model.glb','RUL_DIN')
B,bn=inspect('bridge/model.glb','RUL_BRIDGE')
L,ln=whole(master,lambda n:n.startswith('RUL_LSC_'))
g,gn=load();ground=Hits(g,gn)
for label,t,n in [('hall',H,hn),('LSC',L,ln)]:
 cross=intersect(t,B);print('bridge intersections with',label,len(cross));assert not len(cross)
assert not len(intersect(H,L))
exact=0
for t,n,label in [(H,hn,'hall'),(B,bn,'bridge')]:
 # Count exact duplicates, independent of winding.
 canon=np.array([np.sort(q.view('V24').ravel()) for q in np.ascontiguousarray(t)])
 print(label,'identical triangles',len(t)-len(np.unique(canon,axis=0)))
 assert len(t)==len(np.unique(canon,axis=0))
for label,t,idx in [('hall',H,[1,10,14,15,18,21,24,29,30,40,44,47,48]),('bridge',B,[0,53])]:
 v=t.reshape(-1,3);out=[]
 for i in idx:
  err=np.linalg.norm(v[:,:2]-uv[i],axis=1);j=err.argmin();a,b=en(v[j,:2])
  out.append([i,*verts[i],a,b,v[j,2],a-155235,v[j,2]-35,187849-b,err[j]])
 print(label,'max GIS offset',max(r[-1] for r in out))
 assert max(r[-1] for r in out)<(.019 if label=='bridge' else .0001)
 write('anchors.csv' if label=='hall' else 'bridge/export.csv','v source_E source_N export_E export_N H X Y Z offset_m',out)
def looking_down(t,n):
 # Exclude vertical faces first and narrow the query via a two-metre index.
 e=t[:,1]-t[:,0];f=t[:,2]-t[:,0];m=np.abs(e[:,0]*f[:,1]-e[:,1]*f[:,0])>1e-8
 t=t[m];n=n[m];lo=t[:,:,:2].min(1);hi=t[:,:,:2].max(1)
 cache={}
 def query(point):
  cell=tuple(np.floor(np.array(point)/2))
  if cell not in cache:
   a=np.array(cell)*2
   ok=np.flatnonzero(((hi>=a)&(lo<=a+2)).all(1))
   cache[cell]=Hits(t[ok],n[ok])
  return cache[cell](point)
 return query
roof=looking_down(H,hn);link=looking_down(B,bn)
cells,labels=rows();labels=np.array(labels)
studies=[]
for key in ['R01','R02','R03','R04','R05','R06','R07','R08','R09','R10','R11','R12','R13','R14','R15','R16','R17','R18','R19','R20','R21','R22','R23']:
 m=cells[labels==key]
 tests=[]
 for x,y,h,_ in m:
  r,name=roof([x,y]);b,_=link([x,y])
  if b!=None and (r==None or b>r):r=b;name='bridge'
  tests.append([x,y,h,r,name])
 ok=np.array([[x,y,h,r] for x,y,h,r,n in tests if r!=None]).reshape(-1,4)
 if len(ok):
  residual=ok[:,3]-ok[:,2]
  stats=[*np.round(np.percentile(residual,[10,50,90]),4),np.sum(abs(residual)<.2)]
 else:stats=['','','',0]
 studies.append([key,len(tests),len(ok),len(m)-len(ok),*stats])
write('roof-residuals.csv','patch samples hit missing p10_error median_error p90_error within_20cm',studies)
print('comparison',studies[:8])
probes=[]
for row in read(D/'levels.csv')[1:]:
 key=row['id']
 a=[float(row['example_E']),float(row['example_N'])]
 xy=(a-O)@R.T
 z,name=roof(xy)
 levels_here=cells[labels==key];obs=levels_here[np.linalg.norm(levels_here[:,:2]-xy,axis=1).argmin(),2]
 probes.append([key,*a,row['H_NAVD88'],obs,z,z-obs if z!=None else None,name])
write('probes.csv','patch E N patch_median local_cell_H highest_model_H model_minus_cell mesh',probes)
for s in [7,13,19]:
 vals=[]
 for x in [-1.3,-.6,0,.6,1.3]:
  h,_=link([x,-s]);vals.append(h)
 ref=next(float(r['H']) for r in read(D/'junction.csv') if r['zone']=='center' and r['class']=='6' and float(r['from_m'])<s<float(r['to_m']))
 print('bridge roof',s,ref,np.median(vals),'delta',np.median(vals)-ref);assert abs(np.median(vals)-ref)<.04
# All ground intersections with the study must be limited to post bases.
pairs=intersect(g,B)
print('site intersections',len(pairs),Counter(map(str,bn[pairs[:,1]])),Counter(map(str,gn[pairs[:,0]])))
assert all(str(n)=='RUL_BRIDGE_Split' for n in bn[pairs[:,1]])
assert not any('apron' in n for n in gn[pairs[:,0]])
def within(t,a,b):return ((t.min(1)<b)&(t.max(1)>a)).all(1)
apron=g[gn=='Paths / 4160 crossing apron']
patch=sh.union_all(sh.polygons(apron[:,:,:2]))
print('apron area',patch.area)
assert abs(patch.area-40.172897)<.001
for row in read('bridge/posts.csv'):
 x=float(row['U']);y=-float(row['s']);d=float(row['foot_width'])/2
 foot=box(x-d,y-d,x+d,y+d)
 print('post',x,y,'apron separation',round(foot.distance(patch),4),'base',row['base_H'],'surface',row['center_master_H'])
 assert not foot.intersects(patch)
# Full traversable strip. Test all intersecting ground triangles, not a center ray alone.
strip=box(-8,-18.5,8,-9)
sel=sh.intersects(sh.polygons(g[:,:,:2]),strip)&(g[:,:,2].min(1)>32)
patches=sh.intersection(sh.polygons(g[sel,:,:2]),strip)
cover=sh.union_all(patches).area
height=g[sel,:,2].max()
assert cover>=strip.area-.0001
A=np.vstack((H,L,B))
mask=within(A,[-8,-18.5,34],[8,-9,39.17])
print('passage covered',cover,'of',strip.area,'max conservative ground',height,'blocked AABBs',mask.sum())
assert mask.sum()==0
bt=B[within(B,[-8,-18.5,34],[8,-9,45])]
print('minimum overhead',bt[:,:,2].min(),'clearance lower bound',bt[:,:,2].min()-height)
def rays(t,f,axes,dmax):
 Q=(t[:,:,:2]-f.a)@np.array([f.u,f.v]).T
 count=0
 for x in axes:
  for h in [.04,.43,1.15,2.11]:
   u=Q[:,:,0]-x;z=t[:,:,2]-f.h-h
   area=u*np.roll(z,-1,1)-z*np.roll(u,-1,1)
   m=(area>0).all(1)|(area<0).all(1)
   hits=(np.roll(area[m],-1,1)*Q[m,:,1]).sum(1)/area[m].sum(1)
   assert not ((hits>.185)&(hits<dmax)).any(),(x,h,hits)
   count+=1
 return count
for key,f in doors.items():
 xyz=H[hn=='RUL_DIN_Sill'].reshape(-1,3)
 for x in [-f.span/2,f.span/2]:
  # Dining threshold spans through its side glazing.
  pad=.85*np.sign(x) if key=='Dining' else 0
  assert np.linalg.norm(xyz-[*f.point(x+pad,.084),f.h],axis=1).min()<.00003
 print(key,'clear rays',rays(A,f,np.linspace(f.center-f.span/2+.16,f.center+f.span/2-.16,8),f.landing))
for key in ['crossing_west','crossing_east']:
 pts=[r for r in read('../../student-center/round-5/stations.csv') if r['name']==key and float(r['outward_m'])==0]
 q1,q2=[(np.array([float(r['E']),float(r['N'])])-O)@R.T for r in [pts[0],pts[-1]]]
 f=Run(q1,q2);f.h=35.26
 assert f.v[1]<0
 print(key,'clear rays',rays(A,f,np.linspace(.17,f.w-.17,6),10))
 for r in pts:
  q0=(np.array([float(r['E']),float(r['N'])])-O)@R.T
  z,name=ground(q0)
  assert 'apron' in name and abs(z-f.h)<.0001
  print(key,r['axis'],q0,z)

trees,tree_names=whole(master,lambda n:n.startswith('Trees'))
for key,t in [('hall',H),('bridge',B)]:
 ij=intersect(trees,t)
 print(key,'tree shell intersections',len(ij),Counter(map(str,tree_names[ij[:,0]])))
 if len(ij):print('tree contact bounds',trees[ij[:,0]].min((0,1)),trees[ij[:,0]].max((0,1)))
