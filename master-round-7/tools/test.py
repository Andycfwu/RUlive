from base import *
from read_mesh import load,c,s
def site(name):return name.startswith(('Terrain /','Paths /','Streets /','RUL_BECK_LandingNE','Site7 /','RUL_CARR_F006_Flags')) and not any(w in name for w in ('Datum','Seating','Furnishings','Planting'))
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

get=extract('assets/Livingston.glb')
checks=[]
def test(name,q,value,prior=None):
 h,n=get(q);assert h is not None,(name,q)
 checks.append([name,*q,value,round(h,6),round(1000*(value-h),2),round(1000*(h-prior),2) if prior!=None else '',n])
def en(r):return np.array([float(r['E']),float(r['N'])])
for r in rows('../master-round-6/assets/contacts.csv'):
 test(r['feature']+' '+r['control'],en(r),float(r['target_H']),float(r['terrain_H']))
for r in rows('../modeling/student-center/round-5/contacts.csv'):
 test(r['name'],en(r),float(r['sill_H']),float(r['tested_H']))
historical=len(checks)
for r in rows('../modeling/student-center/round-5/stations.csv'):
 if r['name'].startswith('patio'):test(r['name']+r['axis'],en(r),float(r['trial_H']))
for r in rows('../modeling/beck-hall/round-2/ties.csv'):
 if r['control'] in ('landing_L','landing_R','sill_center') and r['zone']=='NE':
  test('Beck '+r['control'],en(r),37.895)
for r in rows('assets/placements.csv'):
 test('Furniture '+r['site']+' '+r['item'],en(r),float(r['base_H']))
for t in ['carr','beck','patio']:
 for x in ([-2.34,2.34] if t=='patio' else [-2,0,2]):
  for y in ([-.01,.02] if t=='carr' else [1.40,2.1,4.3,5.8] if t=='beck' else [1.64,1.95,2.30,2.58]):
   q=xz(t,[x,y])*[1,-1]+[155235,187849]
   v=(35.65 if y<0 else 35.65-.004*y) if t=='carr' else 37.895-.015*(y-1.38) if t=='beck' else 35.26-.15*sum(y>t for t in (1.8,2.12,2.44))
   test(t+' check',q,v)
with open('assets/contacts.csv','w') as f:
 w=csv.writer(f);w.writerow(['point','E','N','target_H','tested_H','gap_mm','change_mm','surface']);w.writerows(checks)
print(len(checks))
for name,e,n,target,actual,gap,change,source in checks[:historical]:
 if name.startswith('Carr arcade'):
  assert abs(gap)<=abs(gap+change)+.1,(name,gap,change)
 else:assert abs(change)<=.1,(name,change)
for row in checks[historical:]:
 assert abs(row[5])<=.8,row
print(historical,'prior checks preserved or improved,',len(checks)-historical,'local checks passed')
