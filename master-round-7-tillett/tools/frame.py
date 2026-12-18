import numpy as np, sys,os,json,csv
from pathlib import Path
base=Path(__file__).resolve().parents[1]
os.chdir(base)
(base / "build").mkdir(exist_ok=True)
root=base.parent
T=root/'modeling/tillett-hall/round-4/tower-fit'
sys.path[1:1]=[str(T/'src'),str(root/'master-round-7-plaza/tools')]
os.chdir(T)
import site4146 as site
os.chdir(base)
import shapely as sh
from groundread import glb
from surface_read import load,c,s
O=site.origin;M=site.B
def en(p):return np.asarray(p)@M+O
def sd(p):return (np.asarray(p)-O)@M.T
def gl(a):
 a=np.asarray(a);t=en(a[...,:2])-[155235,187849]
 return np.stack([t[...,0],a[...,2]-35,-t[...,1]],-1)
def leg(a):
 return np.concatenate((sd(a[...,[0,2]]*[1,-1]+[155235,187849]),a[...,1:2]+35),axis=-1)
source=root/'master-round-7-carr/assets/Livingston.glb'
def read(path=source,mask=lambda n:True):
 for n,m,t in load(path,mask):
  t[:,:,:2]=sd(t[:,:,:2]@np.array([[c,-s],[s,c]])+[155300,187845])
  yield n,m,t
from scipy.spatial import cKDTree
from functools import lru_cache
import importlib.util
spec=importlib.util.spec_from_file_location('audit',root/'campus-map/tools/audit.py')
audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit);os.chdir(base)

old=lambda n:n in ('Terrain / Fit Lawn','Terrain / Fit WalkSouth')
def local(t):
 return t[((t.max(1)>[-22,-32,29])&(t.min(1)<[49,25,46])).all(1)]
def ground(path=source):return audit.Surface([(n,local(t)) for n,m,t in read(path,lambda n:old(n) or n.startswith("Site7 / Tillett "))])
def points():
 os.chdir(T)
 pts=np.concatenate([site.tile(i["tile"]) for i in site.rows(site.M/"coverage.csv")])
 os.chdir(base)
 return pts[pts[:,3]==2,:3]
if __name__=='__main__':
 print(O,M,site.p.round(2))
 print(sd(np.genfromtxt(T/'feet.csv',delimiter=',',skip_header=1,usecols=(1,2))))
 g=ground()
 for n,m,t in read():
  if len(local(t)) and not n.startswith('RUL_'):print(n,m,len(local(t)))
 p=points()
 for y in [14,12,10.65,9,7,5,3,1,0,-2,-5,-8,-12]:
  x=13.01-.346*y if y>0 else 12.1
  a=p[(abs(p[:,1]-y)<.58)&(abs(p[:,0]-x)<2.6)]
  print(y,x,*[(round(g.sample([i,y])[0],3),g.sample([i,y])[1][-4:]) for i in [x-2,x,x+2]],len(a),np.round(np.percentile(a[:,2],[10,50,90]),3) if len(a) else '')
