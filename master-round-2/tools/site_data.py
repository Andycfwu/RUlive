"""Livingston scene plan. XY in this module means glTF east and south in metres."""
import json,math
from pathlib import Path
import numpy as np
import shapely as sh
from shapely.geometry import Polygon,box,LineString,Point
from shapely.ops import transform
from shapely.affinity import affine_transform
from pyproj.transformer import TransformerGroup
import pyproj,pyogrio
cache=Path('../phase-1a/cache')
pyproj.datadir.append_data_dir(str(cache.resolve()))
t=TransformerGroup(3424,6526,always_xy=True)
assert t.best_available
project={3424:t.transformers[0],3857:pyproj.Transformer.from_crs(3857,6526,always_xy=True)}
F=box(-165,149,275,273)
def local(g):
    return affine_transform(g,[1,0,0,-1,-155235,187849])
def uv(p,q,center=False):
    a=math.radians(36 if center else 36.4)
    c,s=math.cos(a),math.sin(a)
    x,z=(29.32706944,217.62807059) if center else (65,4)
    return x+c*p+s*q,z+s*p-c*q
def frame(g,center=False):
    x,z=uv(0,0,center)
    u,v=uv(1,0,center)
    return affine_transform(g,[u-x,v-z,v-z,x-u,x,z])
def northern(layer):
    return sh.union_all([local(sh.from_wkb(w)) for w in pyogrio.raw.read('../phase-1a/ground/ground.gpkg',layer=layer)[2]])
def layers(name):
    d=json.loads(Path(name).read_text())
    tr=project[d['spatialReference']['latestWkid']]
    for f in d['features']:
        g=f['geometry']
        if 'rings' in g:
            s=Polygon()
            for r in g['rings']:
                s=s.symmetric_difference(sh.make_valid(Polygon(r)))
            yield local(transform(tr.transform,s)),f['attributes']
        else:
            for r in g['paths']:
                yield local(transform(tr.transform,LineString(r))),f['attributes']
buildings={a['BldgNum']:g for g,a in layers('../phase-1a/sources/LIV.json') if g.intersects(F)}
walks=sh.union_all([g for g,a in layers('sources/ruwalk.json')])&F
roads=[(g&F,a['Road_Name'],a['OBJECTID_1']) for g,a in layers('sources/rurd.json') if g.intersects(F)]
parking=sh.union_all([g for g,a in layers('sources/rupark.json')])&F
if __name__=='__main__':
    from PIL import Image, ImageDraw
    from context import aerial
    im=aerial()
    dr=ImageDraw.Draw(im)
    def draw(g,color,w=2):
        for p in sh.get_parts(g):
            if p.geom_type=='Polygon':
                for r in [p.exterior,*p.interiors]:draw(r,color,w)
            elif hasattr(p,'coords') and len(p.coords)>1:dr.line([((x+165)*3,(z-109)*3) for x,z in p.coords],color,w)
    draw(walks,'aqua',1)
    draw(parking,'magenta')
    for g,name,i in roads:
        print(i,name,round(g.length),sh.to_wkt(g.simplify(1),rounding_precision=1)[:145])
        draw(g,'orange')
    for n,g in buildings.items():draw(g,'red',1)
    print('buildings',buildings.keys())
    im.save('build/overlay.png')
    for n in ['roads','walks','landscape']:
        g=northern(n)
        print(n,sh.to_wkt(g&LineString([(-165,148.999),(275,148.999)]),rounding_precision=2)[:600])
