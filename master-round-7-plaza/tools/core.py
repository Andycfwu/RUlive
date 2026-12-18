import sys,os,math,csv,json,numpy as np,shapely as sh
from pathlib import Path
from collections import defaultdict
os.chdir(Path(__file__).resolve().parents[1])
host=Path('../master-round-7/assets/Livingston.glb')
def en(v):return v[...,[0,2,1]]*[1,-1,1]+[235,849,35]
def xyz(v):return ((v-[235,849,35])*[1,-1,1])[...,[0,2,1]]
def lidar():
 p=np.load('../research/livingston/_shared/H8D8.npy');p[:,:2]-=[155000,187000];return p
def terrain(n):
 return n.startswith(('Terrain /','Paths /','Streets /','Site7 /')) and not any(k in n for k in ('Datum','Seating','Furnishings','Planting7','Painted','markings','edges','faces','skirt','Cut edge','seam','crossings')) and not (n.startswith('Site7') and n.endswith('Planting'))
import struct
def glb(path,test):
 raw=path.read_bytes();d=json.loads(raw[20:20+struct.unpack_from('<I',raw,12)[0]])
 offset={n['name']:np.array(n.get('translation',[0,0,0])) for n in d['nodes'] if 'name'in n and test(n['name'])}
 from groundread import glb as read
 for n,a,i in read(path,test):
  a['POSITION']+=offset[n];yield n,a,i
A=np.deg2rad(36.4);mat=np.array([[np.cos(A),-np.sin(A)],[np.sin(A),np.cos(A)]])
def north(p):return np.asarray(p)@mat+[300,845]
def street(p):return (np.asarray(p)-[300,845])@mat.T
def surface(n):
 return n in ('Terrain / South Lawns','Terrain / South Walkways','Paths / Student Center plazas','Terrain / Planting and lawns','Paths / Walks and forecourts','Terrain / Fit WalkSouth','Terrain / Fit Lawn','Terrain / Fit Piazza','Paths / 4160 crossing apron','Paths / A covered walks','Paths / A paving returns') or n.startswith('Site7 /') and n.split()[-1] in ('Brick','Concrete','Mulch')
class Ground:
 def __init__(self,ts):
  self.tags=np.concatenate([np.full(len(v),k,dtype=object) for k,v in ts]);t=np.vstack([v for k,v in ts])
  mask=abs(np.linalg.det(t[:,:2,:2]-t[:,2:,:2]))>1e-8;t=t[mask];self.tags=self.tags[mask]
  self.tree=sh.STRtree(sh.polygons(t[:,:,:2]))
  self.abc=np.linalg.solve(np.concatenate([t[:,:,:2],np.ones_like(t[:,:,2:])],axis=2),t[:,:,2:])[:,:,0]
 def hit(self,q):
  q=np.array(q);hits=self.tree.query(sh.Point(q),predicate='intersects')
  if not len(hits):return -99,'missing'
  v=self.abc[hits]@np.r_[q,1];ix=v.argmax()
  return v[ix],self.tags[hits[ix]]
 def __call__(self,x,y):
  h,n=self.hit([x,y]);assert h>20,(x,y,n);return h
def old():return Ground([(n,en(a['POSITION'])[i]) for n,a,i in glb(host,surface)])
D=Path('build')
def emit(key,data):
 spec={}
 for k,v in data.items():
  f=key.replace(' / ','-').replace(' ','_')+'-'+k+'.bin'
  v.astype('<u4' if k=='indices' else '<f4').tofile(D/f);spec[k]=f
 return spec
C=np.array([231.5163,641.5743])
def unit(angle):return np.array([np.cos(np.deg2rad(angle)),np.sin(np.deg2rad(angle))]).T
def arc(r,a=-86,b=54,n=91):return C+r*unit(np.linspace(a,b,n))
def ring(inner,outer,a,b):return sh.Polygon(np.vstack([arc(outer,a,b),arc(inner,a,b)[::-1]]))
def boxN(*b):return sh.Polygon(north(sh.get_coordinates(sh.box(*b))))
def path(pts,w):return sh.LineString(pts).buffer(w/2,cap_style=2,join_style=1)
def local(pt,angle,x,y):return pt+x*unit(angle)+y*unit(angle+90)
cover=np.array([238.8,645.65])
def coverpoly(w,d):
 return sh.Polygon([local(cover,-36,u*w*.5,v*d*.5) for u,v in [(1,-1),(1,1),(-1,1),(-1,-1)]])

diner_trees=[(-108.22,-101.83),(-108.18,-111.7),(-107.92,-120.42),(-107.83,-130.18)]
