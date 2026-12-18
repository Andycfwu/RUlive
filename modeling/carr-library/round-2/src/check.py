"""Reread the delivered GLB. All tests below use stored coordinates."""

from contact import *
from io import BytesIO
from PIL import Image
import sqlite3, pyproj
from pyproj.transformer import TransformerGroup
import importlib.metadata as meta
import platform

print(
    "Python",
    platform.python_version(),
    [
        (k, meta.version(k))
        for k in (
            "numpy",
            "scipy",
            "shapely",
            "rasterio",
            "pillow",
            "laspy",
            "lazrs",
            "fonttools",
            "pyproj",
        )
    ],
)
pyproj.datadir.append_data_dir(str(TOP / "phase-1a/cache"))
tr = TransformerGroup(3424, 6526, always_xy=True)
assert tr.best_available
raw = json.load(open(TOP / "phase-1a/sources/LIV.json"))


def source(num):
    (f,) = [r for r in raw["features"] if r["attributes"]["BldgNum"] == num]
    if num == 4147:
        print(f["attributes"])
        assert f["attributes"]["BldgAddr"] == "75 Avenue E"
    (ring,) = f["geometry"]["rings"]
    return np.array(tr.transformers[0].transform(*np.array(ring).T)).T


db = sqlite3.connect(
    "file:" + str(TOP / "phase-1a/results/plaza.gpkg") + "?mode=ro", uri=True
)
(wkb,) = db.execute(
    "select geom from Rutgers_footprints where building_id=4178"
).fetchone()
b = sh.from_wkb(wkb[8 + [0, 32, 48, 48, 64][(wkb[3] >> 1) & 7] :])
dist = b.hausdorff_distance(Polygon(source(4178)))
off = np.linalg.norm(source(4147) - en, axis=1).max()
print("4178 Hausdorff / max 4147 ring delta m", dist, off)
assert dist < 1e-5 and off < 1e-6
print("Area and bounds", plan.area, Polygon(en).bounds, "U,V", B)
path = ROOT / "model.glb"
binary = path.read_bytes()
size = struct.unpack_from("<I", binary, 12)[0]
doc = json.loads(binary[20 : 20 + size])
assert doc["scenes"] == [{"nodes": [0]}] and doc["nodes"][0]["name"] == "RUL_CARR"
assert not set(doc) & {"cameras", "animations", "extensions", "skins"}
assert all(
    not set(n) & {"translation", "scale", "matrix", "rotation"} for n in doc["nodes"]
)
assert all(
    n["name"].startswith("RUL_CARR_")
    for n in doc["nodes"][1:] + doc["meshes"] + doc["materials"] + doc["images"]
)
assert not any("uri" in a for a in doc["buffers"] + doc["images"])


def buf(a):
    vv = doc["bufferViews"][a]
    start = 28 + size + vv["byteOffset"]
    return binary[start : start + vv["byteLength"]]


for im in doc["images"]:
    raw = buf(im["bufferView"])
    assert raw == (ROOT / "src" / im["name"][9:]).read_bytes()
    p = Image.open(BytesIO(raw))
    print(im["name"], p.size)
    assert max(p.size) <= 2048
    p.verify()


def attr(i):
    a = doc["accessors"][i]
    return np.frombuffer(
        buf(a["bufferView"]), dtype="<u4" if a["componentType"] == 5125 else "<f4"
    ).reshape(a["count"], -1)


prims = [p for m in doc["meshes"] for p in m["primitives"]]
for p in prims:
    a = p["attributes"]
    idx = attr(p["indices"]).reshape(-1, 3)
    t = attr(a["POSITION"]).astype(float)[idx]
    n = attr(a["NORMAL"])[idx[:, 0]]
    assert abs(np.linalg.norm(n, axis=1) - 1).max() < 0.00001
    assert (
        np.sum(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]) * n, axis=1) > 0
    ).all()
mesh = list(read(path, lambda n: True))
ts = np.concatenate([a for _, _, a in mesh])
allv = ts.reshape(-1, 3)
assert len(ts) < 100000 and len(binary) < 10 * 1024**2
print(
    "Triangles, bytes, meshes, primitives, materials",
    len(ts),
    len(binary),
    len(doc["meshes"]),
    len(prims),
    len(doc["materials"]),
)
print(
    "Model UVH bounds", allv.min(0), allv.max(0), "glTF spans", np.ptp(gl(allv), axis=0)
)
from form import *
summaries=[]
def ray(mesh,pts,select=None):
    t=np.concatenate([a for n,m,a in mesh if not select or n[9:] in select])
    t=t[abs(np.linalg.det(t[:,:2,:2]-t[:,2:,:2]))>1e-8]
    i,j=sh.STRtree(sh.polygons(t[:,:,:2])).query(sh.points(pts),predicate='intersects')
    z=np.full(len(pts),-np.inf)
    if len(i):
        tri=t[j]
        abc=np.linalg.solve(np.concatenate([tri[:,:,:2],np.ones((len(i),3,1))],axis=2),tri[:,:,2,None])[:,:,0]
        np.maximum.at(z,i,(abc[:,:2]*pts[i]).sum(1)+abc[:,2])
    return z

def summary(k,kind,z,h):
    err=z-h
    a=err[np.isfinite(err)]
    vals=[*np.quantile(a,[0,.1,.5,.9,1]),np.quantile(abs(a),.9)] if len(a) else []
    row=[k,kind,len(h),len(a),len(h)-len(a),sum(abs(a)<.2),*[round(v,5) for v in vals],*['']*(6-len(vals))]
    summaries.append(row)
    print(*row)
    return row

deck=next(t for n,m,t in mesh if n.endswith('_R01_Deck'))
anchors=[]
for j,p in enumerate(v[:-1]):
    k=np.linalg.norm(deck[:,:,:2]-p,axis=2).min(1).argmin()
    q=deck[k][np.linalg.norm(deck[k,:,:2]-p,axis=1).argmin()]
    diff=grid(q[:2])-en[j]
    assert np.linalg.norm(diff)<.00003 and abs(q[2]-H)<.00001
    anchors.append([j,*en[j],*grid(q[:2]),q[2],*diff,np.linalg.norm(diff),edge(j).l])
    # Require a single triangle with both endpoints of each original GIS edge.
    assert any(np.linalg.norm(f[:,:2]-p,axis=1).min()<.00003 and np.linalg.norm(f[:,:2]-v[j+1],axis=1).min()<.00003 for f in deck)
for i in [3,6]:print("Anchor",*anchors[i])
table('ring.csv','v GIS_E GIS_N deck_E deck_N deck_H dE dN abs_m length_next_m',anchors)
print('Roof signed model minus observation')
audit=[]
for r in levels[1:]:
    k=r['id']
    pts=[a for a in cells if a['patch']==k]
    p=uv(xy(pts))
    h=np.array([float(a['H_NAVD88']) for a in pts])
    match={n[9:] for n,m,t in mesh if n[9:].startswith(k)}
    a,b=ray(mesh,p),ray(mesh,p,match)
    assert abs(b.max()-float(r['H_NAVD88']))<1.e-5
    summary(k,'highest',a,h)
    summary(k,'intended',b,h)
    for pt,o,t,topH,partH in zip(p,h,pts,a,b):
        audit.append([k,t['E'],t['N'],o,t['count'],*[round(val,5) if np.isfinite(val) else '' for val in (topH,partH,topH-o,partH-o)]])
table('roof.csv','patch test cells hits misses within_20cm min_dH p10_dH median_dH p90_dH max_dH p90_abs',summaries)
table('roof-probes.csv','patch E N cell_H returns highest_H intended_H highest_dH intended_dH',audit)
hosts=[Site(site(p)) for p in (MASTER,FIT)]
for f,a in zip((MASTER,FIT),hosts):
    with f.open('rb') as handle:
        handle.seek(12)
        length=struct.unpack('<I',handle.read(4))[0]
        handle.read(4)
        nodes=json.loads(handle.read(length))['nodes']
        assert sum(n.get('name')=='RUL_CARR' for n in nodes)==int(f==FIT)
    print(f.name,sha(f),len(a.faces))
def groundtest(pt):
    return [val for a in hosts for val in a.hit(pt)]
def near(x):
    return '' if x is None else round(float(x),5)
def contact(pt):
    a,n,b,m=groundtest(pt)
    return [near(a),n,near(b),m]
checks=[r for r in rows(TOP/'modeling/round-6/terrain/approaches.csv') if r['ID']=='4147']
assert len(checks)==132
results=[]
for r in checks:
    p=uv([float(r['E']),float(r['N'])])
    hits=contact(p)
    assert bool(hits[0])==bool(r['host_H'])
    results.append([r['v1'],r['along_m'],r['offset_m'],r['E'],r['N'],r['observed_cell_H'],r['study_H'],*hits])
table('approaches.csv','v1 along_m offset_m E N cell_H priorStudy_H master_H master_surface fit_H fit_surface',results)
diff=[(round(r[9]-float(r[5]),5),r[:5]) for r in results if r[5] and r[9]]
print('Fit minus observed cell available, min and max',len(diff),min(diff),max(diff))
assert sum(bool(r[7]) for r in results)==0 and sum(bool(r[9]) for r in results)==132
for d in ('1','3.5'):
    a=[r for r in results if r[2]==d]
    print('Offset',d,len(a),'Master, Fit',sum(bool(r[7]) for r in a),sum(bool(r[9]) for r in a))
# Actual projected horizontal faces, including the recessed seat joints.
ties=[]
def tie(key,w,x,d,z):
    pt=w.pos(x,d)
    h,n,k,m=groundtest(pt)
    ties.append([key,x,d,*grid(pt),z,near(h),n,near(k),m,near(z-k) if k and z else ''])
for j,x in enumerate([.47,left-.1,door,right+.1,W-.47]):
    for d in [-.18,0,1,3.5]:
        tie('arcade_'+str(j),ne,x,d,seat+fall(x) if d<=0 else '')
for key,x in [('left_jamb',left),('right_jamb',right),('centre',door)]:
    tie(key,ne,x,sill,seat+.016)
    tie(key+'_nose',ne,x,sill+.189,seat+.016)
for tag,w,l in [('SW',sw,W),('NW',nw,L),('SE',se,L)]:
    for x in ([1.92,W-13.026,W-10.131,W-7.237,W-4.342,W-.63] if tag=='SW' else [step*i for i in range(1,7)]):
        tie(tag+'_grade',w,x,0,'')
        tie(tag+'_walk',w,x,1,'')
for j in range(4):
    tie('NE_pier',ne,[.62,14.42,28.13,W-.78][j],.30,35.0)
table('ties.csv','control x_from_view_left outside_m E N design_H master_H master_surface fit_H fit_surface design_minus_fit',ties)
from shapely.geometry import MultiPoint
# Exact piecewise comparison over clipped exported triangles, including recessed joints.
def gap(key):
    gaps=[]
    a=hosts[1]
    for n,m,t in mesh:
        if not n.endswith(key):continue
        for f in t:
            if np.linalg.det(f[:2,:2]-f[2,:2])<1e-6:continue
            p=Polygon(f[:,:2]);coef=np.linalg.solve(np.c_[f[:,:2],np.ones(3)],f[:,2])
            for j in a.tree.query(p,predicate='intersects'):
                q=sh.get_coordinates(p&a.polys[j])
                gaps.extend(np.c_[q,np.ones(len(q))]@(coef-a.abc[j]))
    print(key,len(gaps),'lowest / highest signed gap m',min(gaps),max(gaps))
    return min(gaps)
assert gap('F006_Flags')>0
assert gap('F006_Threshold')>0
old=[]
for r in rows(FIT.parent/'contacts.csv'):
    if r['feature']!='Carr arcade':continue
    p=uv([float(r['E']),float(r['N'])])
    h,n=hosts[1].hit(p);x=W-p[0]
    assert abs(1000*(seat-h)-float(r['target_minus_terrain_mm']))<.02
    old.append([r['control'],*grid(p),near(h),seat,r['target_minus_terrain_mm'],near(seat+fall(x)),round((seat+fall(x)-h)*1000,2),n])
assert len(old)==5
table('baseline.csv','control E N H_ground R1_H R1_mm R2_edge_H R2_mm material',old)
print('control offsets',[(a[0],a[5],a[-2]) for a in old])
for part in ['F006_Threshold','F006_ArcadeSeat']:
    t=np.concatenate([t for n,m,t in mesh if n.endswith('_'+part)])
    h=t[:,:,2].max()
    assert abs(h-{'F006_Flags':seat,'F006_Threshold':seat+.016,'F006_ArcadeSeat':seat-.077}[part])<1e-5
    p=sh.union_all(sh.polygons(t[(abs(t[:,:,2]-h)<1e-6).all(1),:,:2])).convex_hull
    for i,a in enumerate(hosts):
        (hi,x,y),cover=a.stats(p)
        print(part,'master' if i==0 else 'fit',h,'area',round(p.area,4),'coverage',cover,'max',hi,'minimum clearance',near(h-hi) if hi else '-')
        if i==1 and part!='F006_ArcadeSeat':assert cover>.999 and hi<h
        if i==1 and part=='F006_Flags':assert hi<h-.007
for name,t in [(n,t) for n,m,t in mesh if n.endswith('F006_Soffit')]:
    assert t[:,:,2].min()>=soffit-.00001
print('Minimum rib clearance over sill',soffit-seat-.016)
# Check the entire perimeter of every buried support at 0.20 m or finer.
feet=[]
for n,m,t in mesh:
    for k in range(0,len(t)-1,2):
        tri=t[k:k+2]
        if np.ptp(tri[:,:,2])>.00001 or tri[0,0,2]>=35.40 or np.linalg.det(tri[0,:2,:2]-tri[0,2,:2])>=0:continue
        ring=sh.MultiPoint(tri[:,:,:2].reshape(-1,2)).convex_hull
        pts=sh.get_coordinates(sh.segmentize(ring,.2))
        for pt in pts:
            a,na,b,nb=groundtest(pt)
            feet.append([n,*grid(pt),tri[0,0,2],near(a),near(b),near(b-tri[0,0,2]) if b else ''])
table('feet.csv','part E N underside_H master_H fit_H bury_m',feet)
for name in sorted({r[0] for r in feet}):
    a=[r[-1] for r in feet if r[0]==name and r[-1]!='']
    print(name,len(a),min(a),max(a))
print('SHA-256',sha(path))
assert all(r[-1]!='' and r[-1]>0 and r[4]=='' for r in feet)
print('Total underside edge samples',len(feet))
from cloud import cloud
u,vv,z,c,intensity=cloud.T
def examine(k,mask):
    a=z[mask]
    stats=[k,len(a),*[round(float(z),5) for z in np.quantile(a,[0,.1,.5,.9,1])]] if len(a) else [k,0]
    print(*stats)
    samples.append(stats)
samples=[]
on=(u>.47)&(u<W-.47)&(vv>=L-step)&(vv<L-.18)&(c==2)
examine('Covered_ground',on)
examine('Signed_strip_ground',on&(abs(u-(W-door))<2))
print('Raw points above trial top',sum(on&(z>seat)))
for i in range(7):
    examine('SE_'+str(i+1),(abs(vv-(i+.5)*step)<3)&(u>W-1.1)&(u<W+2)&(z>42.6)&(z<43.45))
examine('NE_ledge',(abs(vv-L)<1.7)&(u>1)&(u<W-1)&(z>42.45)&(z<43.5))
table('returns.csv','window count min_H p10 median_H p90 max_H',samples)
# Probe from outside toward the front through all four leaf vision panels.
projected=[]
for name,m,t in mesh:
    t=t[(t[:,:,1].max(1)>L-step-.7)&(t[:,:,1].min(1)<L+1)]
    if len(t):
        projected.append((name,m,t[:,:,[0,2,1]]))
for j in range(4):
    x=W-left-(j+.5)*leaf
    y=ray(projected,np.array([[x,seat+1.54]]))[0]
    assert abs(y-(L+sill+.009))<.0001
    print('First leaf plane',j+1,y)
# Distinguish fitted hardscape and lawn in the approach gap.
sample=[]
for x in np.arange(left,right+.001,.16):
    for d in np.arange(-.18,3.521,.10):
        p=ne.pos(x,d)
        h,n=hosts[1].hit(p)
        sample.append([round(x,3),round(d,3),*grid(p),near(h),n,near(seat-h)])
table('entry-grid.csv','station outward_m E N fit_H fit_material trial_minus_fit',sample)
for d in [-.18,1.02,3.52]:
    a=[r[-1] for r in sample if r[1]==d]
    print('Door width design minus fit',d,min(a),max(a))
