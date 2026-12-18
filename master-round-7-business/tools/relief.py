"""Fit the long planting strip without lifting the edge, slab or surrounding lawn."""
from frame import *
bounds=sh.box(91.48,1.69,95.12,41.94)
def samples():
 a=points()
 p=a[(a[:,3]==2)&sh.contains_xy(bounds,a[:,0],a[:,1]),:3]
 return p[np.arange(len(p))%4!=0],p[::4]
@lru_cache(None)
def fit():
 p,_=samples()
 g=ground()
 dz=p[:,2]-np.array([g.sample(row[:2])[0] for row in p])
 return cKDTree(p[:,:2]),dz
def lift(xy):
 tree,dz=fit()
 d,i=tree.query(xy,k=11)
 dist=np.minimum(xy-bounds.bounds[:2],bounds.bounds[2:]-xy)
 blend=np.minimum(1,dist.min(1)/.58).clip(0,1)
 # Trim isolated ground-class vegetation hits, taper at all four boundaries.
 w=np.exp(-np.square(d/.58))
 values=dz[i]
 mid=np.median(values,axis=1)[:,None]
 residual=np.clip(values,mid-.033,mid+.033)
 return blend*np.clip((w*residual).sum(1)/np.maximum(w.sum(1),1e-7),-.094,.155)
def shape(t):
 sel=sh.contains_xy(bounds,*t[:,:,:2].mean(1).T)
 section=t[sel]
 # Uniform splits inside the bed keep the same linear edges at its rim.
 for _ in range(2):
  a,b,c=section.transpose(1,0,2)
  d,e,f=(a+b)*.5,(b+c)*.5,(c+a)*.5
  section=np.concatenate([np.stack(v,axis=1) for v in ((a,d,f),(d,b,e),(e,c,f),(d,e,f))])
 section[:,:,2]+=lift(section[:,:,:2].reshape(-1,2)).reshape(-1,3)
 return np.concatenate([t[~sel],section])
