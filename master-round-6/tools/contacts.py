from common import *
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

asset=here/'assets/Livingston.glb'
assert hashlib.sha256(asset.read_bytes()).hexdigest()==json.loads((here/'assets/assembly.json').read_text())['sha256']
height=extract(asset)
east=root/'master-round-6-east/assets'
count=0
for f,col in [('coverage','trial_H'),('4147-ground','terrain_H'),('4153-ground','terrain_H')]:
 diffs=[]
 for r in read(east/(f+'.csv')):
  h,_=height(en(r))
  assert h is not None,(f,r)
  diffs.append(abs(h-float(r[col])))
 assert max(diffs)<1e-5
 count+=len(diffs)
 print(f,len(diffs),max(diffs))
assert count==1812
rows=[]
def test(label,src,where,target,key):
 gaps=[]
 for r in read(root/'modeling'/src):
  if not where(r):continue
  h,mesh=height(en(r))
  assert h is not None,(label,r)
  z=float(r[target])
  gap=round((z-h)*1000,2)
  gaps.append(gap)
  rows.append([label,key(r),*en(r),z,round(h,6),gap,mesh])
 print(label,len(gaps),min(gaps),max(gaps))
test('Dining / Club','dining-commons/round-3/exported-sills.csv',lambda r:True,'export_H',lambda r:r['bank']+' '+r['point'])
test('Carr arcade','carr-library/round-1/ties.csv',lambda r:r['control'].startswith('arcade_') and float(r['outside_m'])==-.18,'design_H',lambda r:r['control'])
test('Tillett feet','tillett-hall/round-3/feet.csv',lambda r:True,'toe_H',lambda r:'N'+r['support'])
test('Student Center crossing','student-center/round-5/apron.csv',lambda r:r['name'].startswith('crossing_') and float(r['outward_m'])==0,'proposed_H',lambda r:r['name']+' '+r['axis'])
for kind in ['pier toe','sill']:
 test('Lucy Stone '+kind,'lucy-stone-hall/round-1/contacts.csv',lambda r:r['feature']==kind,'H',lambda r:r['id'])
with (here/'assets/contacts.csv').open('w',newline='') as out:
 w=csv.writer(out)
 w.writerow(['feature','control','E','N','target_H','terrain_H','target_minus_terrain_mm','surface'])
 w.writerows(rows)
