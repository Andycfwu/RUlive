import numpy as np, sys,os,json,csv
from pathlib import Path
base=Path(__file__).resolve().parents[1]
os.chdir(base)
(base / "build").mkdir(exist_ok=True)
root=base.parent
T=root/'modeling/business-school/round-3'
sys.path[1:1]=[str(T/'src'),str(root/'master-round-7-plaza/tools')]

import shapely as sh
from groundread import glb
from surface_read import load,c,s
V=np.loadtxt(root/'research/livingston/4181/measurements/footprint.csv',delimiter=',',skiprows=1,usecols=(2,3))
O=V[2];u=V[1]-O;u/=np.linalg.norm(u);M=np.array([u,[-u[1],u[0]]])
def en(p):return np.asarray(p)@M+O
def sd(p):return (np.asarray(p)-O)@M.T
def gl(a):
 a=np.asarray(a);t=en(a[...,:2])-[155235,187849]
 return np.stack([t[...,0],a[...,2]-35,-t[...,1]],-1)
def leg(a):
 return np.concatenate((sd(a[...,[0,2]]*[1,-1]+[155235,187849]),a[...,1:2]+35),axis=-1)
source=root/'master-round-7-lucy/assets/Livingston.glb'
def read(path=source,mask=lambda n:True):
 for n,m,t in load(path,mask):
  t[:,:,:2]=sd(t[:,:,:2]@np.array([[c,-s],[s,c]])+[155300,187845])
  yield n,m,t
from scipy.spatial import cKDTree
from functools import lru_cache
import importlib.util
spec=importlib.util.spec_from_file_location('audit',root/'campus-map/tools/audit.py')
audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit);os.chdir(base)

def local(t):
 return t[((t.max(1)>[-30,-48,25])&(t.min(1)<[154,105,55])).all(1)]
def ground(path=source):return audit.Surface([(n,local(t)) for n,m,t in read(path,audit.terrain)])

shared=root/'research/livingston/_shared'
def points():
 out=[]
 for name in ['H8D8','H8D12','I8C5','I8C9']:
  a=np.load(shared/(name+'.npy'),mmap_mode='r')
  b=a[(a[:,0]>154915)&(a[:,0]<155180)&(a[:,1]>187440)&(a[:,1]<187737)].copy()
  b[:,:2]=sd(b[:,:2]);out.append(b)
 return np.vstack(out)
contacts=list(csv.DictReader((T/'contacts.csv').open()))
for r in contacts:r['p']=sd([float(r['E']),float(r['N'])])
if __name__=='__main__':
 print(M,sd(V));print("Beck",sd([155097.391,187592.92]))
 for r in contacts:
  if r['point']=='sill':print(r['group'],r['p'].round(2))
 for n,m,t in read():
  a=local(t)
  if len(a) and not n.startswith('RUL_'):print(n,len(a),a.min((0,1)).round(1),a.max((0,1)).round(1))
 a=points();print(a.shape,np.unique(a[:,3],return_counts=True))
