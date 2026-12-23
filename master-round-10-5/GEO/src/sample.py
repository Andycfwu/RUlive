"""Read-only GEO sampler. CLI: python -B out/sample.py 155353.65428 187686.390621 --lod 1"""
import math,json,struct
from pathlib import Path
from functools import lru_cache
import numpy as np,shapely as sh,rasterio

O=Path(__file__).resolve().parent
if O.name!='out':O=O.parent/'out'
MASK={0:'unknown',1:'class 2 median',2:'3DEP 1m DEM',3:'R8 finish',4:'reserved cutout',5:'outer tie'}
def key(e,n):return f'{math.floor(e/250)}_{math.floor(n/250)}'
@lru_cache(None)
def owner():
    g=sh.from_wkb((O/'r8-ownership.wkb').read_bytes())
    sh.prepare(g)
    return g
class Surface:
    def __init__(self,t):
        self.t=t
        self.tree=sh.STRtree(sh.polygons(t[:,:,:2]))
        self.slope=np.linalg.solve(t[:,:2,:2]-t[:,2:,:2],t[:,:2,2:]-t[:,2:,2:])[:,:,0]
    def hits(self,xy):
        j,i=self.tree.query(sh.points(xy),predicate='intersects')
        z=self.t[i,2,2]+((xy[j]-self.t[i,2,:2])*self.slope[i]).sum(1)
        return j,i,z
    def query(self,xy):
        j,i,z=self.hits(xy)
        result=np.full(len(xy),-np.inf)
        np.maximum.at(result,j,z)
        result[~np.isfinite(result)]=np.nan
        return result
@lru_cache(None)
def r8():
    with np.load(O/'r8-floors.npz') as a:
        surf=Surface(a['t'])
        surf.names=a['names'][a['i']]
    return surf
@lru_cache(12)
def terrain(k,lod):
    path=O/'cells'/k/f'terrain-{lod}.glb'
    if not path.exists():return None
    b=path.read_bytes()
    n=struct.unpack_from('<I',b,12)[0]
    doc=json.loads(b[20:20+n])
    def attr(i):
        a=doc['accessors'][i];v=doc['bufferViews'][a['bufferView']]
        return np.frombuffer(b,dtype={5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']],offset=28+n+v.get('byteOffset',0),count=a['count']*(3 if a['type']=='VEC3' else 1)).reshape(-1,3)
    p=doc['meshes'][0]['primitives'][0]
    x,y,z=attr(p['attributes']['POSITION']).astype(float).T
    return Surface(np.c_[x+155235,187849-z,y+35][attr(p['indices'])])
@lru_cache(24)
def grids(k):
    d=O/'cells'/k
    if not (d/'mask.tif').exists():return None
    with rasterio.open(d/'ground.tif') as f, rasterio.open(d/'mask.tif') as g:return f.read(1),g.read(1)
@lru_cache(24)
def flags(k):
    p=O/'review'/(k+'.tif')
    if not p.exists():return None
    with rasterio.open(p) as f:return f.read(1)
def sample(E,N,lod=1,layer=None):
    if lod not in (None,0,1):raise ValueError('GEO provides LOD 0 and LOD 1')
    if not (math.isfinite(E) and math.isfinite(N)):raise ValueError('Use EPSG:6526 metres')
    k=key(E,N);xy=np.array([[E,N]],float)
    a=grids(k)
    i,j=249-math.floor(N)%250,math.floor(E)%250
    mask=0 if a is None else int(a[1][i,j])
    cell=None if mask in (0,4) else float(a[0][i,j])
    protected=bool(sh.intersects_xy(owner(),E,N))
    hits=[]
    if protected or owner().distance(sh.Point(E,N))<.002:
        s=r8()
        _,ix,h=s.hits(xy)
        hits=sorted(set((round(float(z),6),str(s.names[t])) for z,t in zip(h,ix)),reverse=True)
    selected=[h for h,name in hits if layer is None or name==layer]
    if hits or protected:
        z=selected[0] if selected else None
        src='R8' if hits else 'reserved cutout'
    elif layer:
        z=None;src='no matching R8 layer'
    elif lod is None:
        z=cell;src=MASK[mask]
    else:
        m=terrain(k,lod)
        v=m.query(xy)[0] if m else np.nan
        z=float(v) if np.isfinite(v) else None
        src='GEO LOD '+str(lod) if z is not None else 'unknown'
    review=flags(k)
    return dict(key=k,H=z,source=src,cell_H=cell,mask=mask,review=None if review is None else int(review[i,j]),hits=hits,stacked=len({round(x[0],3) for x in hits})>1)
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('E',type=float);p.add_argument('N',type=float)
    p.add_argument('--lod',choices=[0,1],type=int,default=1)
    p.add_argument('--cell',action='store_true');p.add_argument('--layer')
    a=p.parse_args()
    print(json.dumps(sample(a.E,a.N,None if a.cell else a.lod,a.layer)))
