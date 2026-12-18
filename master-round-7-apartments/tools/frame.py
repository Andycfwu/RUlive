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
O=np.array([155300,187845]);M=np.array([[c,-s],[s,c]])
def en(p):return np.asarray(p)@M+O
def sd(p):return (np.asarray(p)-O)@M.T
def gl(a):
 a=np.asarray(a);t=en(a[...,:2])-[155235,187849]
 return np.stack([t[...,0],a[...,2]-35,-t[...,1]],-1)
def leg(a):
 return np.concatenate((sd(a[...,[0,2]]*[1,-1]+[155235,187849]),a[...,1:2]+35),axis=-1)
source=root/'master-round-7-business/assets/Livingston.glb'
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
 return t[((t.max(1)>[-180,-177,23])&(t.min(1)<[235,112,60])).all(1)]
def ground(path=source):return audit.Surface([(n,local(t)) for n,m,t in read(path,audit.terrain)])

shared=root/'research/livingston/_shared'
def points():
 out=[]
 for name in ['H8D8','H8D12','I8C5','I8C9']:
  a=np.load(shared/(name+'.npy'),mmap_mode='r')
  b=a[(a[:,0]>154990)&(a[:,0]<155570)&(a[:,1]>187550)&(a[:,1]<188100)].copy()
  b[:,:2]=sd(b[:,:2]);out.append(b)
 return np.vstack(out)
