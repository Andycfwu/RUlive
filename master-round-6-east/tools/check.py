from common import *
from collections import Counter
import shapely as sh
asset=here/'assets/Livingston-fit.glb'
log=json.loads((here/'assets/assembly.json').read_text())
assert hashlib.sha256(asset.read_bytes()).hexdigest()==log['sha256']
for rec in log['models'].values():
 if 'file' in rec: assert hashlib.sha256((here/rec['file']).read_bytes()).hexdigest()==rec['hash']
def site(name):return name.startswith(('Terrain /','Paths /','Streets /','RUL_BECK_LandingNE')) and 'Datum' not in name
def extract(path):
 ts=[];tags=[]
 for n,m,t in load(path,site):
  t[:,:,:2]=t[:,:,:2]@np.array([[c,-s],[s,c]])+[155300,187845]
  t[:,:,:2]=t[:,:,:2].round(7)
  t=t[np.abs(np.linalg.det(t[:,:2,:2]-t[:,2:,:2]))>1e-8]
  ts.append(t);tags+=[n]*len(t)
 ts=np.vstack(ts)
 tree=sh.STRtree(sh.polygons(ts[:,:,:2]))
 def h(p):
  hits=tree.query(sh.Point(p),predicate='intersects')
  if not len(hits):return None,''
  tt=ts[hits]
  st=np.linalg.solve((tt[:,:2,:2]-tt[:,2:,:2]).transpose(0,2,1),(p-tt[:,2,:2])[...,None])[...,0]
  vals=tt[:,2,2]+(st*(tt[:,:2,2]-tt[:,2,2,None])).sum(1)
  return float(vals.max()),tags[hits[vals.argmax()]]
 return h
a=extract(host);b=extract(asset)
rows=[]
def tie(name,p,z):
 h0,_=a(p);h1,m=b(p)
 rows.append([name,*p,z,h0,h1,round((h1-z)*1000,3) if h1!=None else None,m])
for r in data(4176,'exported-sills'):
 tie(r['bank']+' '+r['point'],en(r),float(r['target_H']))
for r in data(4176,'proposed-ties'):
 if r['entry'] in ['Dining','Club']:tie(r['entry']+' '+r['axis']+' '+r['outward'],en(r),float(r['trial_H']))
for r in data(4145,'ties'):
 if r['zone']=='NE' and r['control'].startswith('landing_'):
  mid=np.mean([en(a) for a in data(4145,'ties') if a['zone']=='NE' and a['control'].startswith('landing_')],0)
  tie('Beck '+r['control'],en(r)*.998+mid*.002+[.0006,.0008],37.895)
for r in data(4181,'contacts'):tie(r['group']+' '+r['point'],en(r),float(r['H']))
for r in data(4181,'supports'):tie(r['id'],np.array([float(r['foot_E']),float(r['foot_N'])]),float(r['seat_H']))
for r in data(4181,'road'):
 p=np.mean([[float(r[q+'_E']),float(r[q+'_N'])] for q in ['low','high']],axis=0)
 tie('road '+r['Y'],p,float(r['proxy_H']))
for r in rows:
 if r[-2] is None or abs(r[-2])>1.1:print(r[0],r[-2],r[-1])
def save(name,headers,items):
 with (here/'assets'/name).open('w',newline='') as f:
  w=csv.writer(f);w.writerow(headers.split());w.writerows(items)
save('ties.csv','point E N target_H round5_H trial_H error_mm surface',rows)
coverage=[];summary={}
for k in names:
 r=read(terrain.parent/(str(k)+'-ground.csv'));seen=0;prior=0
 for item in r:
  p=[float(item['sample_'+q]) for q in ['E','N']]
  h,m=b(p);seen+=int(h!=None);prior+=bool(item['master_H'])
  coverage.append([k,*p,item['offset_m'],item['master_H'],h,m])
 summary[k]=[prior,seen,len(r)]
print(summary)
save('coverage.csv','ID E N offset_m round5_H trial_H mesh',coverage)
edges=[]
for r in read(terrain/'join.csv'):
 p=en(r);q=p.copy()
 if p[0] in (155070,155510):q[0]+=-.0001 if p[0]==155070 else .0001
 if p[1]==187576:q[1]-=.0001
 h,m=b(q)
 edges.append([*p,r['master_H'],h,round((h-float(r['master_H']))*1000,2) if h is not None else None,m])
print('edges',Counter(i[-1] for i in edges),max(abs(i[-2]) for i in edges if i[-2]!=None))
save('join.csv','E N master_H new_H error_mm surface',edges)
checks=[]
for r in read(root/'master-round-5/assets/grades.csv'):
 p=[float(r['x'])+155235,187849-float(r['z'])]
 h0,m=a(p);h1,m=b(p)
 if h0!=None and h1!=None:checks.append(abs(h0-h1))
 elif h0!=h1:raise ValueError(p)
print('prior grades',len(checks),max(checks),sum(np.array(checks)>.0001))
support=[]
for r in data(4146,'controls'):
 if r['group']=='Cap' and r['feature']=='post foot':
  z,m=b(en(r))
  support.append([r['group'],*en(r),r['test_H'],z,round(z-float(r['test_H']),4),m])
save('tillett.csv','group E N trial_toe_H ground_H embedded_m mesh',support)
print('Tillett toe depths',[r[-2] for r in support])
metrics=dict(approaches=summary,join=len(edges),join_error_mm=max(abs(r[-2]) for r in edges),preserved=len(checks),max_preservation_m=max(checks),beck_landing_hits=sum(r[-1]=='RUL_BECK_LandingNE' for r in coverage))
for k,group in [('Business school',('End_','Lobby_')),('Road',('road ',)),('Supports',('S0','S10')),('Beck',('Beck',)),('Dining',('Dining','Club'))]:
 vals=[abs(r[-2]) for r in rows if r[0].startswith(group)]
 metrics[k]={'controls':len(vals),'max_mm':max(vals)}
print(metrics)
(here/'assets/fit.json').write_text(json.dumps(metrics,indent=2))
assert all(a[1]==a[2] for a in summary.values())
assert max(checks)<.0001 and len(checks)==8576 and metrics['join_error_mm']<.1
assert metrics['Business school']['max_mm']<.2 and metrics['Supports']['max_mm']<.1

# Reopen both proposed GLBs to compare the original four-building fit with this extension.
from scipy.spatial import cKDTree
prev=here.parent/'master-round-6-fit/assets/Livingston-fit.glb'
oldlog=json.loads(prev.with_name('assembly.json').read_text())
assert hashlib.sha256(prev.read_bytes()).hexdigest()==oldlog['sha256']
assert oldlog['models']==log['models']
old=extract(prev)
train=np.load(here/'build/train.npy')
test=np.load(here/'build/test.npy')
tr=cKDTree(train[:,:2])
newstats={}
def stats(x):
 a=np.abs(x)
 return dict(n=len(x),median_abs_m=float(np.median(a)),p95_abs_m=float(np.percentile(a,95)),max_abs_m=float(max(a)),mean_signed_m=float(np.mean(x)))
outlines={}
for k in [4147,4153]:
 poly=polys[k]
 source_vertices=np.array([en(r) for r in read(pack/str(k)/"measurements/footprint.csv")])
 assert np.max(abs(rings[k][0]-source_vertices))<1e-6
 # Test only points on the exterior within eight metres, excluding the footprint.
 band=poly.buffer(8).difference(poly)
 sh.prepare(band)
 hold=test[sh.contains_xy(band,*test[:,:2].T)]
 z=np.array([b(p[:2])[0] for p in hold],float)
 assert np.isfinite(z).all()
 err=z-hold[:,2]
 detail=stats(err)
 print(k,'holdout',detail,flush=True)
 save(str(k)+'-outliers.csv','E N lidar_H mesh_H residual_m',np.c_[hold,z,err][np.argsort(abs(err))[::-1][:30]].round(4))
 rows=[]
 for offset,side in [(1,'near'),(3.5,'far')]:
  for r in read(pack/str(k)/'measurements/approaches.csv'):
   p=en(r)+offset*np.array([float(r['outward_E']),float(r['outward_N'])])
   prior=old(p)[0];z,m=b(p);h0=a(p)[0]
   d=tr.query(p)[0];reference=float(r[side+'_H']) if r[side+'_H'] else None
   assert z!=None
   rows.append([r['v1'],r['along_m'],offset,*p,h0,prior,z,m,reference,r[side+'_n'],round(d,3),round(z-reference,4) if reference else None,poly.contains(sh.Point(p))])
 save(str(k)+'-ground.csv','v1 along_m offset_m E N round5_H previous_fit_H terrain_H mesh strip_median_H strip_count nearest_training_m terrain_minus_strip_m inside_footprint',rows)
 hits=[sum(r[i] is not None for r in rows) for i in [5,6,7]]
 newstats[k]=dict(hits=hits,stations=len(rows),inside_footprint=sum(r[-1] for r in rows),holdout=detail,no_strip=sum(r[9] is None for r in rows),nearest_over_metre=sum(r[11]>1 for r in rows),strip_comparison=stats([r[-2] for r in rows if r[-2]!=None]),approach_range=[min(r[7] for r in rows),max(r[7] for r in rows)])
 print(k,newstats[k])
 # Sample every 40 cm along the exterior for the viewer and the building chats.
 outline=[]
 for i,(p,q) in enumerate(zip(rings[k][0][:-1],rings[k][0][1:])):
  for pt in np.linspace(p,q,int(np.ceil(np.linalg.norm(p-q)/.4)),endpoint=False):
   h,m=b(pt);assert h is not None
   outline.append([i,*pt,h,m,round(tr.query(pt)[0],3)])
 save(str(k)+'-perimeter.csv','v1 E N terrain_H mesh nearest_training_m',outline)
 outlines[k]=[[round(e-155235,4),round(z-35,4),round(187849-n,4)] for i,e,n,z,*_ in outline]
 assert hits[2]==len(rows)
metrics.update(east=newstats,previous=oldlog['sha256'])
(here/'assets/fit.json').write_text(json.dumps(metrics,indent=2)+'\n')
(here/'build/outlines.json').write_text(json.dumps(outlines))
