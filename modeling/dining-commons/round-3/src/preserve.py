from intersect import *
from controls import *
from collections import Counter
from heights import looking_down
from pathlib import Path
A,a=whole('../round-2/model.glb');H,h=whole('model.glb')
B,b=whole('bridge/model.glb');OB,ob=whole('../round-2/bridge/model.glb')
C,c=whole('studies/carr-service.glb')
for f,cols in [('stations.csv','entry axis outward E N sill_H'),('landings.csv','entry axis outward E N trial_H'),('approaches.csv','edge distance E N')]:
 def design(path):return [[r[k] for k in cols.split()] for r in read(path)]
 assert design(f)==design('../round-2/'+f)
 print(f,cols,'unchanged')
for f in ['bridge/posts.csv','bridge/anchors.csv','bridge/params.json']:
 assert Path(f).read_bytes()==Path('../round-2/'+f).read_bytes(),f
 print(f,'unchanged')
def tri(t):return Counter(q.tobytes() for q in t)
for m in ['Red','Soffit','Green','Rib','Flight','Landing','StairGlass','StairRail','Roof','Glazing']:
 s=tri(A[a=='RUL_DIN_'+m]);t=tri(H[h=='RUL_DIN_'+m])
 print(m,'R2/R3/shared',sum(s.values()),sum(t.values()),sum((s&t).values()))
 assert s==t
for m in ['Split','Roof','SpanGlass','Stone']:
 assert tri(OB[ob=='RUL_BRIDGE_'+m])==tri(B[b=='RUL_BRIDGE_'+m])
 print('bridge',m,'unchanged')
assert tri(A[(a=='RUL_DIN_Type')&(A[:,:,0].mean(1)<0)])==tri(H[h=='RUL_DIN_Type'])
assert not any(h=='RUL_DIN_Sign')
letters=H[h=='RUL_DIN_CanopyLetters']
d=doors['Dining']
loc=(letters[:,:,:2]-d.a)@np.array([d.u,d.v]).T
print('Club lettering preserved. Dining faces',len(letters),'x and d',loc.min((0,1)),loc.max((0,1)),'H',letters[:,:,2].min(),letters[:,:,2].max())
assert loc[:,:,1].min()>6.733 and letters[:,:,2].min()>39
assert len(H[h=='RUL_DIN_Transom'])==2
for group in ['RUL_LSC_', 'Paths / 4160 crossing apron']:
 X,x=whole(base_master,lambda n:n.startswith(group))
 Y,y=whole(master,lambda n:n.startswith(group))
 print(group,len(X),len(Y),'positions and indices match',np.array_equal(X,Y))
 assert np.array_equal(X,Y) and np.array_equal(x,y)
for m in ['Well','Landing','Flight','StairRail']:
 t=H[h=='RUL_DIN_'+m].reshape(-1,3)
 print(m,'min SE and NE pane setback m',23.118-t[:,0].max(),-27.992-t[:,1].max())
 assert t[:,0].max()<23.118 and t[:,1].max()<-27.992
for tag,t,n in [('candidate',H,h),('study',C,c)]:
 pts=t[np.char.endswith(n,'_Sill')].reshape(-1,3)
 out=[]
 for k,f in doors.items():
  d=np.linalg.norm(pts[:,:2]-f.point(),axis=1)
  near=(d<3)&(abs(pts[:,2]-f.h)<.00002)
  print(tag,k,'sill corners at station',near.sum())
  assert near.any()==(k!='Carr' or tag=='study')
  if not near.any():continue
  for side,x in [('left',-f.span/2),('center',0),('right',f.span/2)]:
   point=f.point(x-.0005*np.sign(x),.035)
   mask=np.char.endswith(n,"_Sill")&(np.ptp(t[:,:,2],axis=1)<.00001)&(np.linalg.norm(np.ptp(t[:,:,:2],axis=1),axis=1)>1.85)&(t[:,:,2].max(1)<36)
   v,_=Hits(t[mask],n[mask])(point)
   assert v is not None and abs(v-f.h)<.000002
   out.append([k,side,*en(point),f.h,v,(v-f.h)*1000])
 write(('studies/' if tag=='study' else '')+'exported-sills.csv','bank point E N target_H export_H error_mm',out)
# Independent geometry of fixed master apron, and two direct door sightlines.
g,gn=load();ground=Hits(g,gn)
points=[];sights=[]
for key in ('crossing_west','crossing_east'):
 r=[j for j in read('../../student-center/round-5/stations.csv') if j['name']==key and float(j['outward_m'])==0]
 q=[]
 for j in r:
  xy=np.array([float(j['E']),float(j['N'])]);w=(xy-O)@R.T;q.append(w)
  z,name=ground(w);points.append([key,j['axis'],*xy,z,(z-35.26)*1000,name])
  assert 'apron' in name and abs(z-35.260)<1e-6
 for camera,eye in [('center',(.4,-8.9)),('direct',(-3.75 if key.endswith('west') else 4.1,-8.4))]:
  for off in (1.63,1.83,2.03):
   feet=sh.union_all([box(u-.255,-4.805,u+.255,-4.295) for u in [-off,off]])
   targets=np.linspace(q[0],q[2],201)
   count=sum(feet.intersects(sh.LineString([eye,v])) for v in targets)
   sights.append([key,camera,off,201,count,201-count,'as modeled' if off==1.83 else 'sensitivity only'])
   if camera=='direct':assert count==0
write('bridge/apron.csv','name axis E N master_H error_mm material',points)
write('bridge/sight.csv','name camera shaft_offset_m samples blocked clear case',sights)
# Enumerate the three grade proposals separately from the unaltered master.
for name,fields in [('existing','entry axis outward E N master_H mesh'),('proposed','entry axis outward E N trial_H trial_minus_master_mm tie_basis confidence')]:
 write(name+'-ties.csv',fields+' status',[[*[r[k] for k in fields.split()],('alternate only' if r['entry']=='Carr' else 'provisional')] for r in read('landings.csv')])
# Survey schedule correspondence, including short jogs.
schedule=read('../../../research/livingston/4176/exterior/edges.csv')
log=[]
for i,r in enumerate(schedule):
 p=verts[i:i+2];xy=np.array([float(r[k]) for k in ('E0','N0','E1','N1')]).reshape(2,2)
 assert np.abs(p-xy).max()<.00001
 group=next(label for limit,label in [(0,'bridge and long return'),(9,'NE court and stair'),(11,'Carr alternate'),(28,'service infill'),(39,'Club projection'),(51,'north return'),(53,'bridge register')] if i<=limit)
 log.append([r['id'],r['look_direction'],r['length_m'],group])
assert len(log)==54
write('edges.csv','edge look length_m treatment',log)
for tag,m,q in [('old',A,a),('new',H,h)]:
 r=m[q=='RUL_DIN_Rib']
 print(tag,'rib extents',r.min((0,1)),r.max((0,1)))
 if tag=='old':old=r
 else:assert max(abs(r.min((0,1))-old.min((0,1))).max(),abs(r.max((0,1))-old.max((0,1))).max())<.00004
