"""Pin the R8 walkable triangle inventory. No changes to the approved GLB."""
from core import *
import struct,sys,pyproj,shapely as sh
sys.path.insert(0,str(M/'master-round-7-plaza/tools'))
from surface_read import load,c,s
def extract():
    f=M/'master-round-8/assets/Livingston.glb'
    asm=M/'master-round-8/assets/assembly.json'
    assert sha(f)==read(asm)['sha256']==read(M/'modeling/round-8/baseline.json')['sha256']
    with f.open('rb') as fd:
        n=struct.unpack_from('<I',fd.read(20),12)[0]
        doc=json.loads(fd.read(n))
    floors=next(t['extras']['floors'] for t in doc['nodes'] if 'outdoorViews' in t.get('extras',{}))
    assert all('mesh' in t and 'children' not in t for t in doc['nodes'] if t.get('name') in floors)
    faces=[];ids=[];inventory=[]
    for name,mat,a in load(f,lambda x:x in floors):
        a[:,:,:2]=a[:,:,:2]@np.array([[c,-s],[s,c]])+[155300,187845]
        ok=abs(np.linalg.det(a[:,:2,:2]-a[:,2:,:2]))>1e-8
        inventory.append([name,mat,len(a),int(ok.sum())])
        if ok.any():
            faces.append(a[ok]);ids.extend([floors.index(name)]*int(ok.sum()))
    a=np.concatenate(faces)
    print('faces',a.shape,len(floors),len(inventory),a.min((0,1)),a.max((0,1)),flush=True)
    tmp=io.BytesIO()
    np.savez_compressed(tmp,t=a,i=np.array(ids,'u1'),names=np.array(floors))
    put(O/'r8-floors.npz',tmp.getvalue())
    table(O/'r8-inventory.csv','name material triangles support_triangles',inventory)
    # Dissolve on a millimetre grid for topology only. The sampler uses unrounded triangles.
    polys=sh.polygons(a[:,:,:2])
    order=np.lexsort((a[:,0,0]//30,a[:,0,1]//30))
    parts=[sh.union_all(polys[group],grid_size=.001) for group in np.array_split(order,max(1,len(a)//3000))]
    g=sh.union_all(parts,grid_size=.001)
    def polygons(g):
        if g.geom_type=='Polygon':return [g]
        if not hasattr(g,'geoms'):return []
        return [x for p in g.geoms for x in polygons(p)]
    masks=sorted(polygons(g),key=lambda x:-x.area)
    exact=sh.MultiPolygon(masks)
    shell=sh.union_all([sh.Polygon(p.exterior) for p in masks],grid_size=.001)
    print('union',len(masks),exact.area,shell.area,[(round(g.area,2),len(g.interiors)) for g in masks[:10]],flush=True)
    tr=pyproj.Transformer.from_crs(6526,4326,always_xy=True)
    for name,geom in [('r8-support',exact),('r8-ownership',shell)]:
        assert geom.is_valid
        put(O/(name+'.wkb'),sh.to_wkb(geom))
        world=sh.transform(geom,tr.transform,interleaved=False)
        save(O/(name+'.geojson'),dict(type='FeatureCollection',features=[dict(id=name,type='Feature',
             properties=dict(campus='livingston',source=read(asm)['sha256'],area_m2=geom.area,confidence='verified' if name=='r8-support' else 'inferred'),
             geometry=sh.geometry.mapping(world))]))
    save(O/'r8.json',dict(path=str(f),sha256=sha(f),allowlist=floors,primitives=len(inventory),support_triangles=len(a),support_area=exact.area,protected_area=shell.area,protected_holes=shell.area-exact.area,bounds=exact.bounds,
        rule='Reference finish at actual hits. Reserve enclosed cutouts. No new terrain inside ownership. Bridge study excluded. Projected WKB in EPSG:6526 at 1 mm, GeoJSON WGS84. Exact hits use original triangles.'))
if __name__=='__main__':extract()
