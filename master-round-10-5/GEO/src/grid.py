"""Publish direct measurements, masks and supported surfaces. Points on grid lines belong to north/east cells."""
from core import *
import sys,shapely as sh,dem,sample
from rasterio.io import MemoryFile
from rasterio.transform import from_origin
from functools import lru_cache
@lru_cache(16)
def obs(k):
    path=C/'obs'/(k+'.npz')
    if not path.exists():return np.full((6,250,250),np.nan,'f4')
    with np.load(path) as f:return f['bands']
def original(k,pad=0):
    """Independent source DEM plus direct class 2 override. Include neighbors even before their meshes exist."""
    z=dem.raster(k,pad)
    mask=np.where(np.isfinite(z),2,0).astype('u1')
    i,j=map(int,k.split('_'))
    for dx in range(-1,2):
        for dy in range(-1,2):
            y=pad-250*dy;x=pad+250*dx
            y0=max(y,0);x0=max(x,0);y1=min(y+250,len(z));x1=min(x+250,len(z))
            if y1<=y0 or x1<=x0:continue
            a=obs(f'{i+dx}_{j+dy}')[0,y0-y:y1-y,x0-x:x1-x]
            ok=np.isfinite(a)
            z[y0:y1,x0:x1][ok]=a[ok]
            mask[y0:y1,x0:x1][ok]=1
    return z,mask
def outer(xy):
    # Project to nearest actual floor triangle. Take the upper surface among coincident hits.
    sf=sample.r8()
    (j,i),dist=sf.tree.query_nearest(sh.points(xy),return_distance=True)
    near=sh.get_coordinates(sh.get_point(sh.shortest_line(sh.points(xy[j]),sf.tree.geometries[i]),1))
    h=sf.t[i,2,2]+((near-sf.t[i,2,:2])*sf.slope[i]).sum(1)
    z=np.full(len(xy),-np.inf);d=np.empty(len(z))
    np.maximum.at(z,j,h);d[j]=dist
    return z,d
@lru_cache(1)
def buffer():return sample.owner().buffer(5)
def protect(xy,z,mask):
    g=sample.owner()
    inside=sh.intersects_xy(g,*xy.T)
    if inside.any():
        hit=sample.r8().query(xy[inside])
        z[inside]=hit;mask[inside]=np.where(np.isfinite(hit),3,4)
    rim=(~inside)&sh.intersects_xy(buffer(),*xy.T)&np.isfinite(z)
    if rim.any():
        n,d=outer(xy[rim])
        a=np.clip(d/5,0,1);a=a*a*(3-2*a)
        z[rim]=a*z[rim]+(1-a)*n;mask[rim]=5
def tiff(k,name,arr,labels,meta,nodata=F):
    w,s,e,n=bounds(k)
    arr=arr.reshape(-1,250,250)
    with MemoryFile() as mem:
        with mem.open(driver='GTiff',crs='EPSG:6526',transform=from_origin(w,n,1,1),width=250,height=250,
                 dtype=arr.dtype,count=len(arr),nodata=nodata,compress='deflate',predictor=3 if arr.dtype.kind=='f' else 2) as f:
            f.write(arr);f.descriptions=labels
            f.update_tags(vertical='NAVD88 metres',source=meta,mask_codes=json.dumps(sample.MASK))
        put(O/'cells'/k/name,mem.read())
def build(k,meta):
    z,m=original(k)
    w,s,e,n=bounds(k)
    g=sample.owner()
    base={int(i):int((m==i).sum()) for i in [0,1,2]}
    if buffer().intersects(sh.box(w,s,e,n)):
        yy,xx=np.indices(z.shape)
        protect(np.c_[w+.5+xx.ravel(),n-.5-yy.ravel()],z.ravel(),m.ravel())
    src='USGS 3DEP NJ_NE6County_B23 DEM 1 m'
    tiles=meta['inputs'].get(k,[])
    if tiles:src+=' + class 2 '+','.join(tiles)
    if np.any(m>=3):src+=' + Livingston R8'
    z[~np.isfinite(z)]=F
    tiff(k,'ground.tif',z,('NAVD88 m',),src)
    tiff(k,'mask.tif',m,('0 unknown 1 measured 2 DEM 3 R8 4 cutout 5 tie',),src,255)
    if tiles:
        a=obs(k).copy();a[~np.isfinite(a)]=F
        tiff(k,'observed.tif',a,('class 2 median m','class 6 median m','class 17 median m','class 9 median m','class 2 count','class 2 range m'),src)
    counts=np.bincount(m.ravel(),minlength=6).tolist()
    row=dict(key=k,bounds=bounds(k),ground=f'cells/{k}/ground.tif',mask=f'cells/{k}/mask.tif',source=src,confidence='inferred')
    details=dict(row=row,counts=counts,base=base,observations=tiles,dem=[dem.info(b)[0].name for b in dem.blocks(k)],hashes={f.name:sha(f) for f in sorted((O/'cells'/k).glob('*.tif'))})
    save(O/'cells'/k/'source.json',details)
    return row
def publish(keys):
    put(O/'sample.py',(B/'src/sample.py').read_bytes())
    meta=read(C/'observations.json')
    c=cells()
    for k in keys:
        if c[k]["status"]!="excluded":build(k,meta)
    index=[read(p)['row'] for k,r in sorted(cells().items()) if r['status']!='excluded' and (p:=O/'cells'/k/'source.json').exists()]
    save(O/'tiles.json',index)
    print('Raster tiles',len(index),flush=True)
if __name__=='__main__':publish(pick(sys.argv[1:]))
