"""Separate diagram surface for camera registration. Never part of model.glb."""
from plan import *
walk=sh.from_wkb((R/'.work/walk.wkb').read_bytes()).simplify(.07)
brick=walk & Polygon([(459,478),(484,470),(519,477),(518,485),(493,485),(480,493),(460,493)])
path=walk-brick
vertices=[];indices=[[],[],[],[]];lookup={}
def add(p):
 if p not in lookup:
  lookup[p]=len(vertices)//3
  vertices.extend([*p,round(grade(p),3)])
 return lookup[p]
for x in range(410,600,6):
 for y in range(315,588,6):
  block=sh.box(x,y,x+6,y+6)
  for k,a in [(0,brick&block),(1,path&block),(3,block-walk)]:
   for poly in pieces(a):
    for t in sh.constrained_delaunay_triangles(poly).geoms:
     pts=list(t.exterior.coords)[:-1]
     if not t.exterior.is_ccw:pts.reverse()
     indices[k].extend(add(p) for p in pts)
(R/'.work/context.json').write_text(json.dumps(dict(vertices=vertices,indices=indices)))
