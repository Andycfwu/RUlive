"""Airborne evidence for site inventory. Never infer clear ground from a missing return."""
from pathlib import Path
import csv,hashlib,laspy,rasterio,numpy as np
from scipy import ndimage as nd
from rasterio.warp import reproject
from rasterio.transform import from_origin
from PIL import Image
base=Path(__file__).resolve().parents[1]
root=base.parent
ft=1200/3937
if __name__=='__main__':
    # Local E - 155000, N - 187000. Half metre cells. Avoid rounding projected coordinates to float32.
    img=np.zeros((4,4400,4400),np.uint8)
    pts=[]
    for folder,catalog in [('phase-1a/cache','phase-1a/sources/assets.csv'),('research/livingston/_shared','research/livingston/_shared/south.csv')]:
        for row in csv.DictReader((root/catalog).open()):
            name=row.get('source_file') or row.get('file')
            if not name.startswith(('H8D','I8C')) or not name.endswith(('.laz','.tif')):continue
            path=root/folder/name
            assert hashlib.file_digest(path.open('rb'),'sha256').hexdigest()==row['sha256']
            print(name,flush=True)
            if name.endswith('tif'):
                with rasterio.open(path) as t:
                    assert t.crs.to_epsg()==6527 and t.count==4
                    # Same NJ state plane datum as working grid
                    for i in range(4):
                        reproject((t.read(i+1)>>8).astype('u1'),img[i],src_crs=t.crs,src_transform=t.transform,
                            dst_crs=t.crs,dst_transform=from_origin(154945/ft,187975/ft,.15/ft,.15/ft),init_dest_nodata=False)
                continue
            with laspy.open(path) as t:
                assert t.header.parse_crs().sub_crs_list[0].to_epsg()==6527
                for a in t.chunk_iterator(1000000):
                    e,n=a.x*ft-155000,a.y*ft-187000
                    ok=(e>-55)&(e<605)&(n>315)&(n<975)&(np.asarray(a.withheld)==0)
                    if ok.any():pts.append(np.c_[e[ok],n[ok],a.z[ok]*ft,np.asarray(a.classification)[ok],np.asarray(a.intensity)[ok]].astype('f4'))
    p=np.vstack(pts);print(np.unique(p[:,3],return_counts=True))
    np.save(base/'build/cloud',p)
    Image.fromarray(img[:3].transpose(1,2,0)).save(base/'build/map.jpg',quality=95)
    np.save(base/'build/bands',img)
    grid=np.zeros((1320,1320),np.float32)
    gr=np.full_like(grid,np.inf)
    def ij(p):return ((975-p[:,1])*2).astype(int).clip(0,1319),((p[:,0]+55)*2).astype(int).clip(0,1319)
    np.maximum.at(grid,ij(p),p[:,2]);q=p[p[:,3]==2]
    np.minimum.at(gr,ij(q),q[:,2]);ground=gr[tuple(nd.distance_transform_edt(~np.isfinite(gr),return_distances=False,return_indices=True))]
    np.savez(base/'build/height',observed=gr,ground=ground,above=np.maximum(grid-ground,0))
