"""Reopen the exported files. This program writes only GEN/proof."""
import sys,platform
from profiles import *
from mesh import local
from collections import defaultdict,Counter
from shapely.geometry import Polygon
from shapely.ops import substring
P=W/'proof'
def read(b):
 doc,get=dec(b)
 assert all(not any(k in n for k in ('translation','rotation','scale','matrix')) for n in doc['nodes'])
 t=[]
 for m in doc['meshes']:
  for pr in m['primitives']:
   xyz=enh(get(pr['attributes']['POSITION']).astype(float))
   ix=get(pr['indices']).reshape(-1,3) if 'indices' in pr else np.arange(len(xyz)).reshape(-1,3)
   t.append(xyz[ix])
 return np.vstack(t)
def analyze(b,id):
 doc,get=dec(b)
 assert len(doc['meshes'])==len(doc['nodes'])==len(doc['materials'])==1
 assert doc['nodes'][0]['name']=='building:'+id and doc['scenes'][0]['nodes']==[0]
 assert not any('uri' in e for e in doc['buffers']+doc.get('images',[]))
 t=read(b);pr=doc['meshes'][0]['primitives'][0]
 n=get(pr['attributes']['NORMAL'])[get(pr['indices']).reshape(-1,3)][:,:,[0,2,1]]*[1,-1,1]
 cross=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);area=np.linalg.norm(cross,axis=1)
 assert np.isfinite(t).all() and np.all(area>1e-9) and np.max(abs(np.linalg.norm(n,axis=2)-1))<1e-6
 assert np.all((n*cross[:,None,:]).sum(2)>=area[:,None]*.9999)
 v,q=np.unique(t.reshape(-1,3),axis=0,return_inverse=True);q=q.reshape(-1,3)
 edges=Counter(zip(q.ravel(),np.roll(q,-1,axis=1).ravel()))
 assert all(c==1 and edges[j,i]==1 for (i,j),c in edges.items())
 assert len(set(map(tuple,np.sort(q,axis=1))))==len(t)
 assert ((t[:,0]-t[0,0])*cross).sum()>0
 up=t[cross[:,2]>1e-9];bottom=t[cross[:,2]<-1e-9]
 roof=project(up);base=project(bottom)
 assert roof.symmetric_difference(base).area<.001
 assert abs(np.sum(cross[cross[:,2]>0,2])/2-roof.area)<.001
 return t,up,bottom,roof
def project(t):
 if not len(t):return sh.Polygon()
 return sh.union_all(sh.polygons(t[:,:,:2]))
class TIN:
 def __init__(self,t):
  self.t=t[abs(np.linalg.det(t[:,:2,:2]-t[:,2:,:2]))>1e-9]
  self.polys=sh.polygons(self.t[:,:,:2]);self.tree=sh.STRtree(self.polys)
  self.slope=np.linalg.solve(self.t[:,:2,:2]-self.t[:,2:,:2],self.t[:,:2,2:]-self.t[:,2:,2:])[:,:,0]
 def z(self,p):
  p=np.asarray(p)
  j,i=self.tree.query(sh.points(p),predicate='intersects')
  h=self.t[i,2,2]+((p[j]-self.t[i,2,:2])*self.slope[i]).sum(1)
  z=np.full(len(p),-np.inf);np.maximum.at(z,j,h);return z
 def clip(self,g):
  ids=self.tree.query(g,predicate='intersects')
  if not len(ids):return 0,None,None
  fragments=sh.intersection(g,self.polys[ids])
  xy,m=sh.get_coordinates(fragments,return_index=True);i=ids[m]
  h=self.t[i,2,2]+((xy-self.t[i,2,:2])*self.slope[i]).sum(1)
  return float(sh.area(fragments).sum()),float(h.min()),float(h.max())
def cut(id,p):
 O,B=frame(id);return sh.transform(p,lambda x:x@B+O)
def cases(ps):
 # Inset probes, independent of the compiler's fragment topology.
 for id in masks:
  g,w=corridor(id)
  yield id,'mapped line reserve',g.buffer(w-.20,cap_style='flat')
 for id,k in [('3893','busch'),('3133','college-avenue')]:
  yield id,'Rutgers walkway inset',rutgers_strip(k,ps[id]).buffer(-.25)
 for key in ['Neck','Undercroft','Loop','Brick','Light','Side']:
  p=Polygon([(float(r['E']),float(r['N'])) for r in readcsv(reserve.read_bytes()) if r['study']==key])
  yield '4153',key,p.buffer(-.08)
 for id,tag,bounds in [
 ('4160','street brow',(39.2,97,43.86,104.2)),('4160','plaza arc',(56.48,11,58.4,24.49)),
 ('4176','bridge-free link',(-8,-18.5,8,-9)),('4176','north porch',(-19.7,-27.45,-9,-23.2)),('4176','Avenue recess',(26.79,-45.2,29.2,-37.6)),
 ('4179','west passage',(81,29.9,104,36.9)),('4179','Joyce court',(151.8,1.2,159.75,13)),('4179','Joyce street',(151.8,-12,159.75,.9)),
 ('4147','entire arcade lane',(-.5,-4.2,43,-2.5)),('4147','bank approach',(8.24,-6.97,12.1,1))]:
  yield id,tag,cut(id,sh.box(*bounds))
def roofStats(roof,q):
 model=roof.z(q[:,:2]);valid=np.isfinite(model)
 diff=abs(model[valid]-q[valid,2])
 return dict(cells=len(q),hits=len(diff),median_abs=round(float(np.median(diff)),3) if len(diff) else None,p90_abs=round(float(np.quantile(diff,.9)),3) if len(diff) else None)
