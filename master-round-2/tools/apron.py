"""Check entire top faces, trim, rail plates and passage clearances after grading.
Use the A handoff's face clipping method, applied to the saved combined mesh.
"""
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

def ground():
    for name,m,t in load(MASTER,lambda n:n.startswith(('Terrain /','Paths /','Streets /')) or n.endswith('Passage floor')):
        mask=((t.min(1)<[-101,-66,39]) & (t.max(1)>[-137,-99,34])).all(1)
        for tri in t[mask]:
            poly=Polygon(tri[:,:2])
            if poly.area>1e-7:
                yield name,poly,np.linalg.solve(np.c_[tri[:,:2],np.ones(3)],tri[:,2])
site=list(ground())
tree=sh.STRtree([p for _,p,_ in site])
def grade(u,v):
    q=sh.Point(u,v)
    return max((site[i][2]@[u,v,1],site[i][0]) for i in tree.query(q,predicate='intersects'))
def extrema(poly):
    for i in tree.query(poly,predicate='intersects'):
        n,p,k=site[i]
        pts=sh.get_coordinates(p.intersection(poly))
        for u,v in pts:yield (k@[u,v,1],u,v,n)

LEVEL = 35.63
SW, NE = -89.8, -74.35
BACK, FRONT = -130., -110.
MID, TOE = -109.30, -108.59
HIGH, LOW = 35.535, 35.44
# A separate footprint per exposed level keeps checks independent of trim.
SLABS = [
    ("Landing", BACK, SW, FRONT, NE, LEVEL),
    ("FrontUpper", FRONT, SW, MID, NE, HIGH),
    ("FrontLower", MID, SW-.84, TOE, NE+.80, LOW),
    ("SWUpper", -113.25, SW-.42, MID, SW, HIGH),
    ("SWLower", -111.05, SW-.84, MID, SW-.42, LOW),
    ("NEUpper", -114.25, NE, MID, NE+.40, HIGH),
    ("NELower", -111.65, NE+.40, MID, NE+.80, LOW),
    ("NERear", BACK, NE, -122., NE+.4, 35.530),
]
FEET = [(x,y,z) for y in (-89.42,-74.73) for x,z in ((-110.24,LEVEL),(-108.79,LOW))]
out={}
parts=defaultdict(list)
for name,m,t in load(MASTER,lambda n:n.startswith('RUL_A_')):parts[name[6:]].append(t)
new={k:np.concatenate(v) for k,v in parts.items()}
def check(label,p,h,ns):
    z,x,y,siteName=max(extrema(p))
    margin=h-z
    print(label,'min clearance mm',round(margin*1000,2),'samples',ns)
    out.setdefault(label,[]).append(dict(margin=margin,stations=ns,u=x,v=y,site=siteName))
    assert margin>.001
for label,x,y,X,Y,h in SLABS:
    a=new[label]
    top=a[a[:,:,2].min(1)>h-.00001]
    assert len(top)==2 and abs(top[:,:,2]-h).max()<.00001
    poly=sh.union_all([Polygon(t[:,:2]) for t in top])
    assert poly.hausdorff_distance(box(x,y,X,Y))<.00002
    assert abs(a[:,:,2].min()-34.9)<.00001
    n=0
    for u in np.linspace(x+.00002,X-.00002,math.ceil((X-x)/.10)+1):
        for v in np.linspace(y+.00002,Y-.00002,math.ceil((Y-y)/.10)+1):
            if label=='Landing' and min(u-x,X-u,v-y,Y-v)>.001:continue
            z,_=grade(u,v);n+=1
            assert 34.9<z<top[0,0,2] and poly.covers(sh.Point(u,v))
    check(label,poly,top[0,0,2],n)
# Trim including nosings, and the metal rail bases.
t=new['Thresholds']
print('Trim minimum mm',round(1000*min(q[:,2].min()-max(extrema(Polygon(q[:,:2])))[0] for q in t if Polygon(q[:,:2]).area>1e-7),2))
for x,y,z in FEET:
    a=new['Transitions']
    pts=a.reshape(-1,3)
    foot=pts[np.linalg.norm(pts[:,:2]-[x,y],axis=1)<.09]
    assert abs(foot[:,2].min()-z)<.00001
    check('Rail base',sh.MultiPoint(foot[:,:2]).convex_hull,z,1)
# Rear long edge and toe of front at 5 cm intervals.
for x in [-130,-108.59]:
    level=35.63 if x==-130 else 35.44
    d=[level-grade(x,v)[0] for v in np.linspace(-89.8,-74.35,310)]
    print('Edge U',x,'exposed height m',round(min(d),5),round(max(d),5))
paths={'SW':(-94.10,-90.65),'NE':(-73.54,-71.75)}
alltri=np.concatenate(list(new.values()))
for strip,(v,V) in paths.items():
    region=box(-132,v,-108.5,V)
    # Test full clear path against candidate geometry, including column and canopy edges.
    mask=((alltri.max(1)>[-132,v,35])&(alltri.min(1)<[-108.5,V,39.851])).all(1)
    near=alltri[mask]
    assert near[:,:,2].min()>39.84
    spans=sh.union_all([Polygon(t[:,:2]) for t in near if Polygon(t[:,:2]).area>1e-8]).intersection(region)
    high,x,y,n=max(extrema(spans))
    print(strip,'clear width',round(V-v,3),'minimum headroom m',round(near[:,:,2].min()-high,6),'at',x,y,'grade',high)
    out[strip]=dict(clearWidth=V-v,minimumHeadroom=near[:,:,2].min()-high)
    assert out[strip]['minimumHeadroom']>4.3
Path('assets/apron.json').write_text(json.dumps(out,indent=2)+'\n')
