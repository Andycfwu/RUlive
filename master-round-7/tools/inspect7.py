from base import *
for tag,prefix in [('carr','RUL_CARR'),('beck','RUL_BECK'),('patio','RUL_LSC')]:
 print(tag)
 d={}
 for n,a,ii in glb(host,lambda x:x.startswith(prefix)):
  p=a['POSITION'];q=loc(tag,p[:,[0,2]])
  k=(np.abs(q[:,1])<8)&(np.abs(q[:,0])<30)&(p[:,1]<5)
  if k.any():d.setdefault(n,[]).append(np.c_[q,p[:,1]+35][k])
 for n,p in d.items():
  q=np.vstack(p);print(n[8:],q.min(0).round(2),q.max(0).round(2))
