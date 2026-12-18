from pathlib import Path
import json,csv,math,numpy as np,shapely as sh
from shapely.geometry import Polygon,Point
R=Path(__file__).resolve().parents[1]
ROOT=R.parents[2]
P=ROOT/'research/livingston/4153/measurements'
origin=np.array([155000.,187000.])
def rows(path):
 with path.open() as f:return list(csv.DictReader(f))
def table(path,head,body):
 with (R/path).open('w',newline='') as f:
  w=csv.writer(f);w.writerow(head.split());w.writerows(body)
v=np.loadtxt(P/'footprint.csv',delimiter=',',skiprows=1,usecols=[2,3])[:-1]-origin
ring=Polygon(v)
assert len(v)==134 and ring.is_valid and not ring.exterior.is_ccw
cells=rows(P/'surface_cells.csv')
q=np.array([[float(r['E'])-155000,float(r['N'])-187000,float(r['H_NAVD88'])] for r in cells])
ids=np.array([r['patch'] for r in cells]);cl=np.array([int(r['class']) for r in cells])
g=q[cl==2]
level={r['id']:float(r['H_NAVD88']) for r in rows(P/'levels.csv')}
def world(p):
 p=np.array(p);return np.stack([p[...,0]-235,p[...,2]-35,849-p[...,1]],-1)
def local(p):
 p=np.array(p);return np.stack([p[...,0]+235,849-p[...,2],p[...,1]+35],-1)
def unit(x):return x/np.linalg.norm(x)
def basis(i,j=None):
 a=v[i];d=unit(v[(i+1)%len(v) if j is None else j]-a)
 return a,np.array([d,[-d[1],d[0]]])
def project(i,x,j=None):
 a,d=basis(i,j);return (np.array(x)-a)@d.T
def point(i,s,t=0,j=None):
 a,d=basis(i,j);return np.array([s,t])@d+a
if __name__=='__main__':
 import matplotlib.pyplot as plt
 fig,ax=plt.subplots(figsize=(8,12),layout='constrained')
 for i in range(1,20):
  x,y,h=q[ids==f'R{i:02}'].T
  ax.scatter(x,y,s=3,label=i)
  ax.text(np.median(x),np.median(y),str(i),fontsize=8,color='k')
 ax.plot(*ring.exterior.xy,lw=.7,color='k')
 for i,p in enumerate(v):
  if i%3==0 or i in [19,20,28,47,48,49,53,89,91,101,103,106,107,109,110,131]:ax.text(*p,str(i),fontsize=7)
 ax.set_aspect('equal');ax.grid(alpha=.25)
 fig.savefig(R/'.work/roof.png',dpi=110)
