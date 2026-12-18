"""Compare the two OSM leads to the Rutgers wing and actual master walk triangles.
These derived map coordinates stay in the audit only, separate from the model.
"""
from site_data import *
import csv
from shapely.ops import nearest_points
import json,struct,math
from pathlib import Path
from collections import defaultdict
import numpy as np
import shapely as sh
from shapely.geometry import Polygon,box
MASTER=Path('assets/RuLive-Master.glb')
c,s=math.cos(math.radians(36.4)),math.sin(math.radians(36.4))
def load(path,include):
    raw=Path(path).read_bytes()
    n=struct.unpack_from('<I',raw,12)[0]
    d=json.loads(raw[20:20+n])
    def attr(i):
        a=d['accessors'][i]; b=d['bufferViews'][a['bufferView']]
        t=np.dtype({5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']])
        k={'SCALAR':1,'VEC3':3}[a['type']]
        return np.ndarray((a['count'],k),dtype=t,buffer=raw,
            offset=28+n+b.get('byteOffset',0)+a.get('byteOffset',0),
            strides=(b.get('byteStride',k*t.itemsize),t.itemsize))
    def walk(i,offset):
        node=d['nodes'][i]; name=node.get('name','')
        if 'mesh' in node and not include(name):return
        assert not set(node)&{'rotation','scale','matrix'}, name
        offset=offset+node.get('translation',[0]*3)
        if 'mesh' in node:
            for pr in d['meshes'][node['mesh']]['primitives']:
                xyz=attr(pr['attributes']['POSITION'])+offset
                x,z,y=xyz.T
                uvh=np.column_stack([(x-65)*c+(y-4)*s,(x-65)*s-(y-4)*c,z+35])
                yield name,d['materials'][pr['material']]['name'],uvh[attr(pr['indices']).reshape(-1,3)]
        for j in node.get('children',[]):yield from walk(j,offset)
    for i in d['scenes'][0]['nodes']:yield from walk(i,np.zeros(3))

out=Path('audit/handoff')
def to_street(g):
    return affine_transform(g,[c,s,s,-c,-65*c-4*s,-65*s+4*c])
area=box(-51,23,57,77)
ring=[(float(r['easting_m'])-155235,187849-float(r['northing_m'])) for r in csv.DictReader(open('../phase-1a/results/footprint_vertices.csv')) if r['block']=='B']
foot=to_street(Polygon(ring))
walk=to_street(northern('ru_walkways'))&area
actual=[]
for name,mat,t in load(MASTER,lambda n:n.startswith('Paths /')):
    t=t[((t.min(1)[:,:2]<[57,77]) & (t.max(1)[:,:2]>[-51,23])).all(1)]
    shapes=sh.polygons(t[:,:,:2])
    actual.extend(shapes[sh.area(shapes)>1e-6])
actual=sh.union_all(actual)&area
tr=pyproj.Transformer.from_crs(4326,6526,always_xy=True)
leads={}
for f in json.load(open('../phase-1a/ground/reference/osm_entrances.geojson'))['features']:
    e,n=tr.transform(*f['geometry']['coordinates'])
    q=to_street(Point(e-155235,187849-n))
    wall=nearest_points(q,foot.exterior)[1]
    outer=q.y>50
    section=LineString([wall,(wall.x,wall.y+(16 if outer else -13))])
    props=f['properties']
    leads['outer' if outer else 'court']={**props,'EN_m':[e,n],'UV_m':[q.x,q.y],
        'wall_UV_m':[wall.x,wall.y],'marker_offset_m':wall.distance(q),
        'Rutgers_walk_gap_m':wall.distance(section&walk),'master_path_gap_m':wall.distance(section&actual)}
print(leads)
(out/'B-leads.json').write_text(json.dumps(leads,indent=2)+'\n')
a,b=leads['outer'],leads['court']
assert a['marker_offset_m']<1 and b['marker_offset_m']<1
assert 1.5<a['Rutgers_walk_gap_m']<1.8 and 5.5<a['master_path_gap_m']<5.8

def pt(p):return 40+(p[0]+51)*9,86+(77-p[1])*9
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1052" height="650" viewBox="0 0 1052 650" font-family="Arial,sans-serif" fill="#212935">',
     '<rect width="1052" height="650" fill="#fff"/>','<rect x="40" y="86" width="972" height="486" fill="#e9ede6"/>']
def text(x,y,label,size=17,bold=False,fill='#212935',anchor='start'):
    svg.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{700 if bold else 400}" fill="{fill}">{label}</text>')
def draw(g,fill,stroke='none',width=1):
    for p in sh.get_parts(g.simplify(.04)):
        if p.geom_type!='Polygon':continue
        path=''
        for r in [p.exterior,*p.interiors]:
            path+='M'+'L'.join('%.2f %.2f'%pt(q) for q in r.coords)+'Z'
        svg.append(f'<path d="{path}" fill-rule="evenodd" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>')
text(40,36,'Livingston Apartments B     /     Rear wing',24,True)
text(40,63,'Parking side at top   ·   +U runs southeast   ·   +V runs northeast   ·   Ground plan, metres',15)
draw(walk,'#addbd5')
draw(actual,'#fefcf6','#bdbdb8')
draw(walk,'none','#16877e',1.4)
draw(foot&area,'#394859')
text(560,338,'4178   /   Rear wing',19,True,'#fff','middle')
text(565,362,'70.85 m along the outer wall',15,False,'#dde5eb','middle')
for l,tag in [(a,'Outer lead'),(b,'Court lead')]:
    x,y=pt(l['UV_m'])
    svg.append(f'<circle cx="{x}" cy="{y}" r="8" fill="#ca193d" stroke="white" stroke-width="3"/>')
    dy=-1 if l is a else 1
    svg.append(f'<path d="M{x} {y+dy*8} v{dy*81} h-20" fill="none" stroke="#ca193d" stroke-width="2"/>')
    sx,sy=x-145,y+dy*89
    svg.append(f'<rect x="{sx}" y="{sy-17}" width="125" height="34" rx="6" fill="#b90e33"/>')
    text(sx+62,sy+6,tag,16,True,'white','middle')
text(575,116,'Parking approach',16,True)
text(535,538,'Courtyard',16,True)
text(40,605,'Teal outline   Rutgers walkway     /     Cream   Current master paths     /     Red   Entrance leads, unverified',16,True)
text(40,633,'Rutgers GIS  ·  © OpenStreetMap contributors, ODbL  ·  openstreetmap.org/copyright  ·  Map for review only',14)
svg.append('</svg>')
(out/'B-plan.svg').write_text('\n'.join(svg))
