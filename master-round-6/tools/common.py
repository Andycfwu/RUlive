from pathlib import Path
import sys, json, csv, hashlib, numpy as np, shapely as sh,rasterio
here=Path(__file__).resolve().parents[1]
root=here.parent
terrain=root/'modeling/round-6/terrain'
pack=root/'research/livingston'
sys.path[:0]=[str(pack/'_shared'),str(root/'master-round-5/tools')]
from read_mesh import load,c,s
from survey import polys,T,pyproj,rings
host=root/'master-round-5/assets/RuLive-Master.glb'
assert hashlib.sha256(host.read_bytes()).hexdigest()=='7d65ac3a8071b264e6275d6ec19f15f9a8d9d8ead3442aae6e1536f659527061'
def read(p):return list(csv.DictReader(p.open()))
def data(k,f):return read(root/'modeling'/names[k]/'round-2'/(f+'.csv'))
def en(r):return np.array([float(r['E']),float(r['N'])])
names={4181:'business-school',4145:'beck-hall',4176:'dining-commons',4146:'tillett-hall'}
def shapejson(p):
 d=json.loads(p.read_text())
 tr=T if d['spatialReference']['latestWkid']==3424 else pyproj.Transformer.from_crs(3857,6526,always_xy=True)
 for g in d['features']:
  key='rings' if 'rings' in g['geometry'] else 'paths'
  parts=[]
  for z in g['geometry'][key]:
   v=np.array(tr.transform(*np.array(z)[:,:2].T)).T
   parts.append(sh.Polygon(v).buffer(0) if key=='rings' else sh.LineString(v))
  yield g['attributes'],(sh.symmetric_difference_all(parts) if key=='rings' else sh.union_all(parts))
walk=sh.union_all([g for _,g in shapejson(pack/'field/walk.json')]).buffer(0)
roads=list(shapejson(root/'phase-1a/cache/rurd.json'))
park=sh.union_all([g for _,g in shapejson(root/'phase-1a/cache/rupark.json')])
