from terrain import *
def looking_down(t,n):
 # Exclude vertical faces first and narrow the query via a two-metre index.
 e=t[:,1]-t[:,0];f=t[:,2]-t[:,0];m=np.abs(e[:,0]*f[:,1]-e[:,1]*f[:,0])>1e-8
 t=t[m];n=n[m];lo=t[:,:,:2].min(1);hi=t[:,:,:2].max(1)
 cache={}
 def query(point):
  cell=tuple(np.floor(np.array(point)/2))
  if cell not in cache:
   a=np.array(cell)*2
   ok=np.flatnonzero(((hi>=a)&(lo<=a+2)).all(1))
   cache[cell]=Hits(t[ok],n[ok])
  return cache[cell](point)
 return query
