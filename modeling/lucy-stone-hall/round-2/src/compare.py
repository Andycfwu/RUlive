from check import *
from host import hosts
_,ground=hosts()
old=rows(R.parent/'round-1/contacts.csv')
new=rows(R/'contacts.csv')
checks=[]
for r in old:
 k=r['feature']
 if k not in ('pier toe','sill'):continue
 pts=lambda x:np.array([float(x['E']),float(x['N'])])
 other=min((x for x in new if x['feature']==k),key=lambda x:np.linalg.norm(pts(x)-pts(r)))
 delta=np.linalg.norm(pts(other)-pts(r))
 h,m=ground(pts(r)-origin)
 assert h
 checks.append([r['id'],k,*(pts(r)),r['H'],h,round(1000*(float(r['H'])-h),1),other['id'] if delta<.03 else 'retired',round(delta,3)])
table('legacy.csv','id kind E N H H6 offset_mm match nearest_m',checks)
for k in ['pier toe','sill']:
 a=[r for r in checks if r[1]==k];print(k,len(a),min(x[6] for x in a),max(x[6] for x in a),[x[0] for x in a if x[7]=='retired'])
for k in ['door study','sill','pier toe']:
 ds=[1000*(float(x['proposed_H'])-float(x['Hfit'])) for r,x in zip(new,rows(R/'site.csv')) if r['feature']==k];print(k,len(ds),round(min(ds),1),round(max(ds),1))
res=[]
for i,st,depth in [(91,[1,2.5,4.5,6,8],4.65),(106,[13.4,15.3,17,19.9,21.4],18),(20,[8.3],18),(109,[49.5],18)]:
 for s in st:
  p=point(i,s,1.8);q0=point(i,s,-depth-1.8)
  for z in [37.25,38.39,39.53]:
   res.append([i,s,z,*ray([*p,z],[*q0,z]),*ray([*q0,z],[*p,z])])
table('passage.csv','face station H front distance reverse back_distance',res)
print([x for x in res if x[3]!='clear'][:8])
prev=decode(R.parent/'round-1/model.glb')[1]
for k in prev:
 if k.startswith('R0') or k.startswith('R1'):assert np.array_equal(prev[k],b[k]),k
