from pathlib import Path
import numpy as np,hashlib,shapely as sh,sys
R=Path(__file__).resolve().parents[1]
root=R.parents[2]
sys.path.insert(0,str(root/'master-round-5/tools'))
from read_mesh import load,c,s
def surfaces(clip):
 path=R/'.work/master.glb'
 assert hashlib.sha256(path.read_bytes()).hexdigest()=='95fcadf882cd198bf98718c92e4d79c800131e8dad7d67a9c332fd499fa06eac'
 ts=[];tags=[]
 for name,m,t in load(path,lambda n:n.startswith(('Terrain /','Paths /','Streets /')) and 'Datum' not in n):
  t[:,:,:2]=t[:,:,:2]@np.array([[c,-s],[s,c]])+[155300,187845]
  t=t[((t[:,:,:2].max(1)>clip[:2])&(t[:,:,:2].min(1)<clip[2:])).all(1)]
  t=t[np.abs(np.linalg.det(t[:,:2,:2]-t[:,2:,:2]))>1e-8]
  if len(t):ts.extend(t);tags+=[name]*len(t)
 t=np.array(ts);tree=sh.STRtree(sh.polygons(t[:,:,:2]))
 def hit(p):
  res=[]
  for i in tree.query(sh.Point(p),predicate='intersects'):
   x,y,z=t[i];a,b=np.linalg.solve(np.array([x[:2]-z[:2],y[:2]-z[:2]]).T,p-z[:2])
   res.append((round(z[2]+a*(x[2]-z[2])+b*(y[2]-z[2]),6),tags[i]))
  return max(res) if res else (None,'')
 return hit
