import json,shapely as sh
from shapely.ops import nearest_points
d=json.load(open('build/maps.json'))
b=sh.union_all([sh.Polygon(z[0],z[1:]).buffer(0) for parts in d['buildings'].values() for z in parts])
w=sh.union_all([sh.Polygon(z[0],z[1:]).buffer(0) for z in d['walk']]).difference(b.buffer(2))
for p,j,xy in json.load(open('build/places.json')):
 g=sh.Point(xy);pt=nearest_points(g,w)[1]
 if b.contains(g) or pt.distance(g)>6:print('in' if b.contains(g) else '--',p,j,xy,round(pt.x),round(pt.y))
