import numpy as np, sys,os,json,csv
from pathlib import Path
base=Path(__file__).resolve().parents[1]
os.chdir(base)
(base / "build").mkdir(exist_ok=True)
root=base.parent
B=root/'modeling/carr-library/round-2'
sys.path[1:1]=[str(B/'src'),str(root/'master-round-7-plaza/tools')]
import data,measure
import shapely as sh
from groundread import glb
from surface_read import load,c,s
w=data.edge(6)
O=data.grid(w.p);M=np.stack([w.x,w.d])@data.B
def en(p):return np.asarray(p)@M+O
def sd(p):return (np.asarray(p)-O)@M.T
def gl(a):
 a=np.asarray(a);t=en(a[...,:2])-[155235,187849]
 return np.stack([t[...,0],a[...,2]-35,-t[...,1]],-1)
def leg(a):
 return np.concatenate((sd(a[...,[0,2]]*[1,-1]+[155235,187849]),a[...,1:2]+35),axis=-1)
source=root/'master-round-7-beck/assets/Livingston.glb'
def read(path=source,mask=lambda n:True):
 for n,m,t in load(path,mask):
  t[:,:,:2]=sd(t[:,:,:2]@np.array([[c,-s],[s,c]])+[155300,187845])
  yield n,m,t
def scan():
 cwd=Path.cwd()
 os.chdir(B)
 try:
  p,ix=measure.load('Carr entrance')
  return measure.rot(p,155.9)[:,[0,2,1]]+[20.73,-3.72,35.58],ix
 finally:os.chdir(cwd)
def lidar():
 cache=Path('build/cloud.npy')
 if not cache.exists():
  import laspy
  vals=[]
  with laspy.open(root/'phase-1a/cache/H8D8.laz') as f:
   assert [i.to_epsg() for i in f.header.parse_crs().sub_crs_list]==[6527,6360]
   for r in f.chunk_iterator(1500000):
    x,y,z=[np.asarray(v)*1200/3937 for v in (r.x,r.y,r.z)]
    m=(abs(x-155310)<59)&(abs(y-187532)<60)&(np.asarray(r.withheld)==0)
    vals.append(np.c_[sd(np.c_[x[m],y[m]]),z[m],np.asarray(r.classification)[m]])
  np.save(cache,np.concatenate(vals))
 return np.load(cache)
if __name__=='__main__':
 print(data.W,data.L,O,M,w.l,np.linalg.det(M));print(sd(data.en)[6:8])
 p,ix=scan();print(len(p),p.min(0),p.max(0))
 for n,m,t in read():
  a=t[((t.max(1)>[-8,-25,32])&(t.min(1)<[51,14,43])).all(1)]
  if len(a):print(n,m,len(t),len(a),a.min((0,1)).round(2),a.max((0,1)).round(2))
 print(lidar().shape)
from scipy.spatial import cKDTree
from functools import lru_cache
import importlib.util
spec=importlib.util.spec_from_file_location('audit',root/'campus-map/tools/audit.py')
audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit);os.chdir(base)
W=data.W;L=data.L
def edge(x):
 return 35.65+.021*np.maximum(0,1-x/7.5)-.033*np.maximum(0,(x-35)/(W-35))
def old(n):
 return n in ['Terrain / Fit Lawn','Terrain / Fit WalkSouth','Site7 / carr Brick','Site7 / carr Concrete','Site7 / carr Mulch']
def local(t):
 return t[((t.max(1)>[-11,-42,29])&(t.min(1)<[56,22,44])).all(1)]
@lru_cache(None)
def ground():
 return audit.Surface([(n,local(t)) for n,m,t in read(mask=old)])
