"""Reference WAY points are comparison stations only. Keep raster and mesh columns distinct."""
from core import *
import sample,pyproj,rasterio
def run():
    way=M/'master-round-9/WAY/out/entrances.geojson'
    stations={v['properties']['buildingId']:v for v in read(way)['features']}
    tr=pyproj.Transformer.from_crs(4326,6526,always_xy=True)
    prior={r['id']:r for r in csv.DictReader((R/'out/heights.csv').open())}
    new={r['id']:r for r in csv.DictReader((O/'heights.csv').open())}
    paths=[way,R/'out/heights.csv']
    rows=[]
    for name,(x,y,k) in read(SEED)['centers'].items():
        v=stations[k]
        E,N=tr.transform(*v['geometry']['coordinates'][:2])
        p=R/'out'/name/'ground.tif';paths.append(p)
        with rasterio.open(p) as ds:
            h=float(next(ds.sample([(E,N)]))[0])
            assert np.isfinite(h) and h!=ds.nodata
        a=sample.sample(E,N,0);b=sample.sample(E,N,1)
        assert a['H'] is not None and b['H'] is not None
        rows.append([name,k,v['properties']['id'],round(E,5),round(N,5),round(h,4),round(b['cell_H'],4),round(a['H'],4),round(b['H'],4),
            b['source'],prior[k]['ground_m'],new[k]['ground_m'],prior[k]['roof_m'],new[k]['roof_m']])
    table(B/'checks/anchors.csv','campus id reference E N R9_cell R10_cell R10_LOD0 R10_LOD1 source R9_ring R10_ring R9_roof R10_roof',rows)
    save(B/'checks/anchor-inputs.json',{str(p):sha(p) for p in paths})
if __name__=='__main__':run()
