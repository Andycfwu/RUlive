"""Exact segment clips. Use both GEO variants, with R8 actual finish triangles."""
from profiles import *
import sys
from functools import lru_cache
sys.path.insert(0,str(GEO))
import sample
from collections import defaultdict
pins={}
def fetch(path):
 b=path.read_bytes();pins[str(path)]=sha(b);return b
def pin(path):
 if str(path) not in pins:fetch(path)
def data(path):return json.loads(fetch(path))
def table(path):return readcsv(fetch(path))
def dump(path,obj):save(path,(json.dumps(obj,sort_keys=True,allow_nan=False,separators=(',',':'))+'\n').encode())
def db(path):return {r['id']:r for r in table(path)}
def setup():
 for p in ['sample.py','r8.json','r8-ownership.wkb','r8-support.wkb','r8-floors.npz','assets.json','tiles.json','levels.json','provenance.json']:pin(GEO/p)
 global meshes
 meshes={(r['cells'][0],r['lod']):r for r in data(GEO/'assets.json')}
@lru_cache(24)
def geo(k,l):
 if (k,l) not in meshes:return None
 a=meshes[k,l];f=GEO/a['path'];pin(f);assert pins[str(f)]==a['sha256']
 return sample.terrain(k,l)
def surfaces(p,keys,lods=(0,1)):
 if sample.owner().intersects(p):yield 'R8',sample.r8()
 for k in keys:
  for l in lods:
   s=geo(k,l)
   if s is not None:yield str(l),s
def contacts(edges,ss):
 # All mesh breakpoints on every boundary segment, including inside rings.
 segments=sh.linestrings(edges)
 v=edges[:,1]-edges[:,0];vs=(v*v).sum(1)
 for label,s in ss:
  line,ix=s.tree.query(segments,predicate='intersects')
  if not len(ix):continue
  cuts=sh.intersection(segments[line],s.tree.geometries[ix])
  q,j=sh.get_coordinates(cuts,return_index=True);a=line[j];i=ix[j]
  H=s.t[i,2,2]+((q-s.t[i,2,:2])*s.slope[i]).sum(1)
  u=((q-edges[a,0])*v[a]).sum(1)/vs[a]
  yield label,a,u,H,q,cuts,i
def boundary(triangles):
 sides=Counter()
 for t in triangles:
  xy=[tuple(p[:2]) for p in t]
  for v,q in zip(xy,xy[1:]+xy[:1]):sides[tuple(sorted((v,q)))]+=1
 return np.array([list(e) for e,c in sides.items() if c==1],float)
class Foundation:
 def __init__(self,p,keys,d):
  self.ss=list(surfaces(p,keys));self.d=d
 def __call__(self,items,base):
  t=[pts for pts,idx,_,_ in items if len(pts)==3 and all(v[2]==base for v in pts)]
  edges=boundary(t)
  assert len(edges)>0
  xy,ix=np.unique(edges.reshape(-1,2),axis=0,return_inverse=True);ix=ix.reshape(-1,2)
  # Use actual baked float locations, including at the outer limits of a tile.
  q=enh(__import__('mesh').local(np.c_[xy,np.zeros(len(xy))]))[:,:2]
  edge=q[ix]
  samples=list(contacts(edge,self.ss))
  assert samples,'No terrain beneath this building'
  low=np.full(len(xy),np.inf);hits=[];labels=set()
  for label,a,u,z,point,cuts,i in samples:
   hits.extend(z);labels.add(label)
   for b,t in [(0,u),(1,1-u)]:
    near=t<1e-6;np.minimum.at(low,ix[a[near],b],z[near])
  missing=int((~np.isfinite(low)).sum())
  low[~np.isfinite(low)]=min(hits)
  # Conservative lower hull. Clip every segment to all covering planes.
  low=np.minimum(low-.22,self.d['grade']-.06)
  shift=np.zeros(len(xy))
  for _,a,u,z,*rest in samples:
   l,r=ix[a].T
   residual=(1-u)*low[l]+u*low[r]-z+.16
   np.maximum.at(shift,l,residual);np.maximum.at(shift,r,residual)
  bottom=low-shift
  beds={tuple(p):float(h) for p,h in zip(xy,bottom)}
  self.report=dict(perimeter_m=round(float(sh.length(sh.linestrings(edge)).sum()),4),segments=len(edge),clips=len(hits),missing_vertices=missing,surfaces='|'.join(sorted(labels)),low_H=round(float(min(hits)),4),high_H=round(float(max(hits)),4),base_min=round(float(bottom.min()),4),base_max=round(float(bottom.max()),4))
  return [([(x,y,beds.get((x,y),min(hits)-.25) if z==base else z) for x,y,z in pts],idx,m,uv) for pts,idx,m,uv in items]
@lru_cache(30)
def obs(k):
 f=GEO.parent/'cache/obs'/(k+'.npz')
 if not f.exists():return None
 with np.load(io.BytesIO(fetch(f))) as a:return a['bands'],a['holdout']
def returns(keys,p):
 roof=[];test=[];direct=[]
 for k in keys:
  v=obs(k)
  if v is None:continue
  z,hold=v;origin=np.array(k.split('_'),float)*250
  for j,rows in [(1,roof),(0,direct)]:
   r,c=np.where(np.isfinite(z[j]));q=np.c_[c+.5,249.5-r]+origin
   keep=sh.contains_xy(p.buffer(-.75) if j else p.buffer(2),*q.T)
   rows.append(np.c_[q[keep],z[j,r[keep],c[keep]]])
  a=hold[:,:3].astype(float);a[:,:2]+=origin
  test.append(a[sh.contains_xy(p.boundary.buffer(1.25),*a[:,:2].T)])
 return tuple(np.vstack(rows) if rows else np.empty((0,3)) for rows in [roof,test,direct])
def held(q):return (np.floor(q[:,0]/3)+2*np.floor(q[:,1]/3))%5==0
