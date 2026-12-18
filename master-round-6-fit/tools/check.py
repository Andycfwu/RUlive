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
