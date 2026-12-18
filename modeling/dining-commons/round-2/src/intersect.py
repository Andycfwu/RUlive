"""Pairwise separating axis test. Including planar edge axes catches coplanar contact."""
from terrain import *
def intersect(A,B):
 l=B.min(1);r=B.max(1);a=A.min(1);b=A.max(1)
 selects=[];eps=.000002
 for i in np.where(((b>=l.min(0)-eps)&(a<=r.max(0)+eps)).all(1))[0]:
  idx=np.where(((b[i]>=l-eps)&(a[i]<=r+eps)).all(1))[0]
  selects.extend([(i,j) for j in idx])
 if not selects:return np.zeros((0,2),int)
 pairs=np.array(selects)
 for start in range(0,len(pairs),20000):
  pp=pairs[start:start+20000];x=A[pp[:,0]];y=B[pp[:,1]]
  u=np.roll(x,-1,1)-x;v=np.roll(y,-1,1)-y
  n=np.cross(u[:,0],u[:,1]);m=np.cross(v[:,0],v[:,1])
  axes=[n,m]
  for i in range(3):
   axes.extend([np.cross(n,u[:,i]),np.cross(m,v[:,i])])
   for j in range(3):axes.append(np.cross(u[:,i],v[:,j]))
  axis=np.stack(axes,2)
  proj1=x@axis;proj2=y@axis
  tol=eps*np.linalg.norm(axis,axis=1)
  sep=(proj1.min(1)>proj2.max(1)+tol)|(proj2.min(1)>proj1.max(1)+tol)
  pp[sep.any(1)]=-1
 return pairs[pairs[:,0]>=0]
def whole(path,accept=lambda n:True):
 d=list(meshes(Path(path),accept))
 return np.vstack([v for k,v in d]),np.concatenate([np.repeat(k,len(v)) for k,v in d])
if __name__=='__main__':
 from collections import Counter
 b,bn=whole('bridge/model.glb')
 for t,tn in [whole('model.glb'),whole(master,lambda n:n.startswith('RUL_LSC_'))]:
  idx=intersect(t,b);print(len(idx),Counter(zip(tn[idx[:,0]],bn[idx[:,1]])).most_common(10))
  if len(idx):print(t[idx[:,0]].min((0,1)),t[idx[:,0]].max((0,1)))
