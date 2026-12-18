from controls import *
from pyproj import Transformer
d=json.loads((P.parents[1]/'field/walk.json').read_text())
tr=Transformer.from_crs(3857,6526,always_xy=True)
pieces=[]
for f in d['features']:
 shape=Polygon()
 for r in f['geometry']['rings']:
  p=np.array(tr.transform(*np.array(r)[:,:2].T)).T-origin
  shape=shape.symmetric_difference(Polygon(p).buffer(0))
 pieces.append(shape)
w=sh.union_all(pieces).intersection(sh.box(414,317,595,585))
(R/'.work/walk.wkb').write_bytes(sh.to_wkb(w))
for i in [20,27,103,106,109,130,91,102,49]:
 print(i, w.intersection(sh.LineString([v[i],v[i+1]])).wkt[:260])
