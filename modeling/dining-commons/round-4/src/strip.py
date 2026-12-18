"""Supplement exact polygon clearance with repeatable 250 mm sample grid."""
from intersect import *
from controls import *
from collections import Counter
G,N=load()
def subset(t):
 return (t[:,:,0].min(1)<=8)&(t[:,:,0].max(1)>=-8)&(t[:,:,1].min(1)<=-9)&(t[:,:,1].max(1)>=-18.5)
g=subset(G)
ground=Hits(G[g],N[g])
def underside(path):
 t,n=whole(path)
 k=subset(t)&(t[:,:,2].min(1)>38)
 return Hits(t[k]*[1,1,-1],n[k])
old=underside('../round-3/bridge/model.glb')
new=underside('bridge/model.glb')
out=[];gap=[]
for u in np.arange(-8,8.01,.25):
 for v in np.arange(-18.5,-8.99,.25):
  xy=np.array([u,v])
  z,s=ground(xy);assert z is not None
  a,an=old(xy);b,bn=new(xy)
  assert (a is None)==(b is None)
  if b is None:out.append([u,v,*en(xy),s,z,None,None,None,None]);continue
  if abs(a-b)>1e-5:print("change",u,v,an,bn,a-b)
  out.append([u,v,*en(xy),s,z,bn,-b,-b-z,(a-b)*1000]);gap.append(-b-z)
write('bridge/grid.csv','U V E N terrain H_ground overhead H_soffit clearance delta_R3_mm',out)
print('250 mm grid',len(out),'ground no misses. Overhead',len(gap),'open sky',len(out)-len(gap),'min',min(gap))
controls=[]
for r in read('../../../master-round-6/assets/contacts.csv'):
 if r['feature'] not in ('Dining / Club','Student Center crossing'):continue
 xy=(np.array([float(r['E']),float(r['N'])])-O)@R.T
 z,n=Hits(G,N)(xy);assert abs(z-float(r['target_H']))<.000001
 controls.append([r['control'],*en(xy),r['target_H'],z,(z-float(r['target_H']))*1000,n])
assert len(controls)==12
write('master-check.csv','control E N target_H sampled_H error_mm surface',controls)
def bankset(t,n):
 mask=(abs(t[:,:,0]).min(1)<7)&(t[:,:,1].min(1)<3.9)&(t[:,:,1].max(1)>-1)
 return Counter((mat,p.tobytes()) for mat,p in zip(n[mask],t[mask]))
base=bankset(*whole('../../student-center/round-5/model.glb'))
candidate=bankset(*whole('../../student-center/round-6/model.glb'))
print('4160 crossing',sum(base.values()),sum(candidate.values()),'removed',sum((base-candidate).values()),'added',sum((candidate-base).values()))
assert base==candidate
assert (len(out),len(gap))==(2535,741)
assert all(abs(row[-1])<.01 or abs(row[-1]+24)<.01 for row in out if row[-1] is not None)
assert sum(row[-1] is not None and row[-1]<-23.99 for row in out)==23
