"""Read the shipped mesh in State Plane metres. Coordinates inside the authoring tools
subtract 155000 / 187000 for readability. Heights stay absolute."""
import sys,csv,math,json,re
from pathlib import Path
import numpy as np,shapely as sh
from scipy.spatial import cKDTree
from collections import defaultdict,Counter
base=Path(__file__).resolve().parents[1]
root=base.parent
out=base/'assets'; work=base/'build'
sys.path[:0]=[str(root/k) for k in ('campus-map/tools','research/livingston/_shared')]
import audit as au,survey as sv
offset=np.array([155000,187000])
source=root/'master-round-7-apartments/assets/Livingston.glb'
def floor(n):
    if n in ['Bridge / Garden deck','RUL_CARR_F006_Flags','RUL_CARR_F006_Threshold','RUL_BECK_LandingNE','Beck / Mat','Beck / Lip','Beck / Drain']:return True
    if re.search(r'Datum|Furnishings|Seating|Lights|Shelter| Planting$|faces|skirt|Cut edge|South seam|terrace walls|lawn seat',n):return False
    return bool(re.match('^(Terrain|Paths|Streets|Site7|Commons|Facade [BC] / Passage)',n))
def rows(file):
    with file.open() as f:return list(csv.DictReader(f))
def write(name,data):
    with (out/name).open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(data[0])); w.writeheader();w.writerows(data)
def xy(r):return np.array([float(r['E']),float(r['N'])])-offset
def geom(test= floor,path=source):
    for name,t in au.triangles(path,test):
        t[:,:,:2]-=offset
        yield name,t
class Site(au.Surface):
    def query(self,q):
        q=np.asarray(q);j,i=self.tree.query(sh.points(q),predicate='intersects')
        z=self.t[i,2,2]+np.sum((q[j]-self.t[i,2,:2])*self.slope[i],1)
        h=np.full(len(q),-np.inf);np.maximum.at(h,j,z)
        names=np.full(len(q),'missing',object);ok=z==h[j];names[j[ok]]=self.names[i[ok]]
        return h,names
def surface(path=source):return Site(list(geom(floor,path)))
def frame(x,y,bearing):
    a=math.radians(bearing)
    return np.array([x,y]),np.array([[math.cos(a),math.sin(a)],[-math.sin(a),math.cos(a)]])
frames={k:frame(*a) for k,a in dict(abc=(300,845,-36.4),club=(222.19601,582.892719,54),beck=(118.94428,579.020107,-36.12),dining=(269.352227,589.230375,-36),patio=(283.5855285,658.5594445,54),lucy=(480,475,-36.12),en=(0,0,0)).items()}
def world(k,x,y):
    o,m=frames[k];return np.array([x,y])@m+o
def point(k,p):
    o,m=frames[k];return (p-o)@m.T
def records():
    for d in sorted(root.glob('master-round-7*')):
        for file in ['placements.csv','planting.csv']:
            path=d/'assets'/file
            if not path.exists():continue
            for i,r in enumerate(rows(path)):
                if r.get('site')=='carr':continue # superseded
                yield d.name,file,i+2,r,xy(r),r.get('item') or r.get('kind') or r['type']
def zone(x,y):
    if y>=700:
        if (y>898 and x>275) or (y>879 and 350<x<407):return '02'
        if x<220 or (x<245 and y>875):return '01'
        return '03' if x<370 else '04'
    if y>606 and x>367:return '05'
    if (x<82 and y>474) or (x<158 and y>621):return '06'
    if x<192 and y>474:return '07'
    if y>=614:return '08' if x<267 else '09'
    if x<312 and y>551 and (x<291 or y>562):return '10'
    if x<180:return '11'
    if x<366 and y>=451:return '12'
    if x<449 and y>=423:return '13'
    if x>=449 and y>=347:return '14'
    return '15'
def zones():
    return {str(i+1).zfill(2):v for i,v in enumerate(['A and Henry’s plaza','Rear lots and D','B and central greenway','C and Joyce Kilmer east','East perimeter and service lots','Business and Rockafeller','Beck and west walk','Green and amphitheater','Student Center and east court','Dining and Club','Southwest fields and parking','Carr and south lawn','Tillett and Towers walk','Lucy Stone and the circles','Quads edge and southern approaches'])}
