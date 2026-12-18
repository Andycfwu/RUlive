from intersect import *
from controls import *
from collections import Counter
g,gn=load()
def pairs(file):
 t,n=whole(file)
 region=t[:,:,:2].mean(1)
 mask=(t[:,:,2].min(1)<36)
 candidates=t[mask]
 names=n[mask]
 ij=intersect(g,candidates)
 return Counter((str(gn[i]),str(names[j]),candidates[j].tobytes()) for i,j in ij)
for folder in ('','bridge/'):
 a=pairs('../round-3/'+folder+'model.glb')
 b=pairs(folder+'model.glb')
 print(folder or 'hall',sum(a.values()),sum(b.values()),'expanded terrain triangle pairs R3 and R4')
 for op,diff in [('-',a-b),('+',b-a)]:
  print(op,Counter((site,m) for (site,m,tri),k in diff.items() for _ in range(k)))
 if folder:assert a==b
# Check the unchanged projecting closure against the actual end cap and soffit.
T,n=whole('../../student-center/round-6/model.glb')
sel=(np.abs(T[:,:,0]).max(1)<2.25)&(T[:,:,1].min(1)<.1)&(T[:,:,1].max(1)>-.5)&(T[:,:,2].max(1)<39.37)&(T[:,:,2].max(1)>36)
print('4160 projected returns',Counter(n[sel].tolist()))
for name in sorted(set(n[sel])):
 q0=T[sel&(n==name)]
 print(name,'station range',-q0[:,:,1].max(),-q0[:,:,1].min(),'Hmax',q0[:,:,2].max())
# True perpendicular set-out from the tilted GIS segment. The study station axis differs by ~2.6 degrees.
a,b=uv[0],uv[53];axis=(b-a)/np.linalg.norm(b-a)
normal=np.array([-axis[1],axis[0]])
Q=(T[:,:,:2]-a)@np.array([axis,normal]).T
zone=(Q[:,:,0].min(1)>=-.08)&(Q[:,:,0].max(1)<=np.linalg.norm(b-a)+.08)&(Q[:,:,1].max(1)<.55)&(Q[:,:,1].min(1)>-.33)&(T[:,:,2].max(1)<39.37)&(T[:,:,2].max(1)>36)
print('Perpendicular to GIS edge',Q[zone,:,1].max(),'H',T[zone,:,2].max())
print('Fixed finish only',[(m,round(Q[zone&(n==m),:,1].max(),5)) for m in np.unique(n[zone])])
