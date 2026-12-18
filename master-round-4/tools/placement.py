"""Read master geometry directly and verify the placement controls and primary roof levels."""
import csv, json, sqlite3, struct
from pathlib import Path
import numpy as np
import pyproj, shapely
from pyproj.transformer import TransformerGroup
from shapely.geometry import Polygon
from shapely.ops import transform

out = Path(__file__).resolve().parent
master = out.parent
phase = master.parent / 'phase-1a'
db = sqlite3.connect(f'file:{phase}/results/plaza.gpkg?mode=ro&immutable=1', uri=True)
plans = {}
for block, raw in db.execute('select block,geom from Rutgers_footprints'):
    assert int.from_bytes(raw[4:8], 'little') == 6526
    plans[block] = shapely.from_wkb(raw[8 + [0,32,48,48,64][(raw[3]>>1)&7]:])
pyproj.datadir.append_data_dir(str(phase/'cache'))
group = TransformerGroup(3424,6526,always_xy=True)
assert group.best_available
liv = json.loads((phase/'sources/LIV.json').read_text())
assert liv['spatialReference']['latestWkid']==3424
def plan(number):
    rings = next(f['geometry']['rings'] for f in liv['features'] if f['attributes']['BldgNum']==number)
    shape = Polygon()
    for ring in rings:
        shape = shape.symmetric_difference(Polygon(ring))
    return transform(group.transformers[0].transform,shape)
plans['LSC'] = plan(4160)
report = {'B_check_m':plan(4178).hausdorff_distance(plans['B'])}
with (phase/'results/roof_sections.csv').open() as f:
    bands = list(csv.DictReader(f))
data = (master/'assets/RuLive-Master.glb').read_bytes()
n = struct.unpack_from('<I',data,12)[0]
g = json.loads(data[20:20+n])
def attr(i):
    a=g['accessors'][i]
    v=g['bufferViews'][a['bufferView']]
    dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a['componentType']])
    k={'VEC3':3,'SCALAR':1}[a['type']]
    offset=28+n+v.get('byteOffset',0)+a.get('byteOffset',0)
    return np.ndarray((a['count'],k),dt,data,offset,(v.get('byteStride',dt.itemsize*k),dt.itemsize))
def triangles(node,origin):
    assert not any(k in node for k in ('matrix','rotation','scale'))
    pos = origin + node.get('translation',[0,0,0])
    if 'mesh' in node:
        for p in g['meshes'][node['mesh']]['primitives']:
            xyz=attr(p['attributes']['POSITION'])+pos
            en=xyz[:,[0,2,1]]*[1,-1,1]+[155235,187849,35]
            yield en[attr(p['indices']).reshape(-1,3)]
    for i in node.get('children',[]): yield from triangles(g['nodes'][i],pos)
for key in ('A','B','C','LSC'):
    node=next(item for item in g['nodes'] if item.get('name')=='RUL_'+key)
    tri=np.vstack(list(triangles(node,np.zeros(3))))
    points=tri.reshape(-1,3)
    anchors=[]
    for i,v in enumerate(list(plans[key].exterior.coords)[:-1]):
        d=(points[:,0]-v[0])**2+(points[:,1]-v[1])**2
        j=d.argmin()
        if d[j]<1e-6:
            anchors.append(dict(index=i,source=v,export=points[j,:2].tolist(),offset_m=float(np.sqrt(d[j]))))
    pair=max(((a,b) for i,a in enumerate(anchors) for b in anchors[:i]),key=lambda ab:np.linalg.norm(np.subtract(ab[0]['source'],ab[1]['source'])))
    heights=[float(b['roof_navd88_m']) for b in bands if b['block']==key]
    result=dict(anchors=pair,upward_triangle_area_at_level_m2={})
    for h in heights:
        t=tri[np.max(abs(tri[:,:,2]-h),axis=1)<.0002]
        area=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,2]/2
        result['upward_triangle_area_at_level_m2'][str(h)]=round(float(area[area>0].sum()),2)
    if key=='LSC':
        # Reference the revised door pair. Keep the old point explicitly labeled.
        p=np.load(master/'../master-round-3/build/points.npy')
        with (master/'../master-round-3/sources/stations.csv').open() as table:
            center=next(r for r in csv.DictReader(table) if r['entry']=='Street' and r['station']=='pair1_center')
        east,north=float(center['E']),float(center['N'])
        result['revised_street_pair_EN']=[east,north]
        result['nearest_ground_return_m']=float(np.hypot(p[:,0]+155235-east,187849-p[:,1]-north).min())
        result['round1_nearest_ground_return_m']=float(np.hypot(p[:,0]+155235-155353.45348,187849-p[:,1]-187688.39868).min())
        result['roof_samples']=[]
        k=np.deg2rad(36)
        for u,v,h in [(36,57,41.011),(21,21,44.327),(36.5,92.5,46.346),(45.5,92.5,43.811),(6.5,.5,49.026),(6.5,11.5,46.5),(70,22,48.454)]:
            e=155264.32706944+np.cos(k)*u+np.sin(k)*v
            north=187631.37192941-np.sin(k)*u+np.cos(k)*v
            a,b,c=tri.transpose(1,0,2)
            cross=np.cross(b-a,c-a)
            tri2=tri[cross[:,2]>1.e-7]
            a,b,c=tri2.transpose(1,0,2)
            r,s=np.linalg.solve(np.stack([b[:,:2]-a[:,:2],c[:,:2]-a[:,:2]],2),([e,north]-a[:,:2])[:,:,None])[:,:,0].T
            keep=(r>=0)&(s>=0)&(r+s<=1)
            top=float((a[:,2]+r*(b-a)[:,2]+s*(c-a)[:,2])[keep].max())
            result['roof_samples'].append(dict(u=u,v=v,reported_class6_median=h,master_height=top))
    report[key]=result
(master/'assets/placement.json').write_text(json.dumps(report,indent=2)+'\n')
print(report)
