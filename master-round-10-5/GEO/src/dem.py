"""Public USGS 3DEP COG. Read only full-resolution blocks needed by requested cells including halo."""
from core import *
import requests,pyproj,struct,sys,shutil,time
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from rasterio.io import MemoryFile
from rasterio.windows import Window
from scipy.ndimage import map_coordinates
TR=pyproj.Transformer.from_crs(6526,26918,always_xy=True)
BASE='https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/1m/Projects/NJ_NE6County_B23/'
def url(tag,xml=False):
    x,y=divmod(tag,1000)
    return BASE+('metadata/' if xml else 'TIFF/')+f'USGS_1M_18_x{x}y{y}_NJ_NE6County_B23.'+('xml' if xml else 'tif')
def req(u,pair=None):
    for i in range(4):
        try:
            r=requests.get(u,headers={'Range':'bytes=%d-%d'%pair} if pair else {},timeout=30,stream=True)
            r.raise_for_status()
            if pair:
                assert r.status_code==206 and r.headers['Content-Range'].startswith('bytes %d-%d/'%pair)
                assert len(r.content)==pair[1]-pair[0]+1
            return r.content
        except requests.RequestException:
            if i==3:raise
            time.sleep(i+1)
def name(tag):return str(tag)[2:] if tag//1000==54 else str(tag)
@lru_cache(None)
def head(tag):
    fn=C/(name(tag)+'.hdr')
    if not fn.exists():put(fn,req(url(tag),(0,65535)))
    meta=fn.with_suffix('.xml')
    if not meta.exists():put(meta,req(url(tag,True)))
    assert 'NAVD88' in meta.read_text() and 'meters' in meta.read_text()
    h=fn.read_bytes()
    with MemoryFile(h) as mem,mem.open() as f:
        assert f.crs.to_epsg()==26918 and f.res==(1,1) and f.block_shapes==[(512,512)] and f.width==10012
        x,y=f.transform.c,f.transform.f
    assert h[:4]==b'II*\0'
    at=struct.unpack_from('<I',h,4)[0]
    tags={a:(b,c,d) for a,b,c,d in (struct.unpack_from('<HHII',h,at+2+12*i) for i in range(struct.unpack_from('<H',h,at)[0]))}
    assert tags[324][:2]==tags[325][:2]==(4,400)
    return h,x,y,tags[324][2],tags[325][2]
def info(b):
    tag,i,j=b
    h,x,y,op,lp=head(tag)
    k=(i*20+j)*4
    start=struct.unpack_from('<I',h,op+k)[0]
    length=struct.unpack_from('<I',h,lp+k)[0]
    return C/f'{tag}-{i}-{j}.lzw',start,length
def blocks(k,pad=24):
    w,s,e,n=bounds(k)
    X,Y=TR.transform([w-pad,w-pad,e+pad,e+pad],[s-pad,n+pad,s-pad,n+pad])
    for a in range(int(min(X)//10000),int(max(X)//10000)+1):
        for b in range(int(min(Y)//10000)+1,int(max(Y)//10000)+2):
            tag=a*1000+b
            _,x,y,_,_=head(tag)
            for i in range(max(0,int((y-max(Y)-2)//512)),min(20,int((y-min(Y)+2)//512)+1)):
                for j in range(max(0,int((min(X)-x-2)//512)),min(20,int((max(X)-x+2)//512)+1)):
                    yield tag,i,j
def fetch(b):
    path,start,size=info(b)
    if path.exists() and path.stat().st_size==size:return
    data=req(url(b[0]),(start,start+size-1))
    put(path,data)
@lru_cache(48)
def block(tag,i,j):
    fn,off,size=info((tag,i,j))
    h,x,y,op,_=head(tag)
    buf=bytearray(h)
    struct.pack_into('<I',buf,op+4*(20*i+j),len(h)+4)
    data=fn.read_bytes()
    assert len(data)==size
    with MemoryFile(bytes(buf)+struct.pack('<I',size)+data+data[-4:]) as f,f.open() as ds:
        a=ds.read(1,window=Window(512*j,512*i,512,512),boundless=False)
        a[a==ds.nodata]=np.nan
    return a
def raster(k,pad=0):
    w,s,e,n=bounds(k)
    y,x=np.indices((250+2*pad,)*2)
    E,N=TR.transform(x+w+.5-pad,n-y-.5+pad)
    z=np.full(E.shape,np.nan,dtype='f4')
    for tag in sorted({a[0] for a in blocks(k,pad)}):
        _,ox,oy,_,_=head(tag)
        xx=E-ox-.5
        yy=oy-N-.5
        ids=[(i,j) for t,i,j in blocks(k,pad) if tag==t]
        i0=min(i for i,j in ids)*512;j0=min(j for i,j in ids)*512
        a=np.full((max(i for i,j in ids)*512+512-i0,max(j for i,j in ids)*512+512-j0),np.nan,'f4')
        for i,j in ids:
            arr=block(tag,i,j)
            r=i*512-i0;c=j*512-j0
            a[r:r+len(arr),c:c+arr.shape[1]]=arr
        fill=map_coordinates(a,[yy-i0,xx-j0],order=1,mode='constant',cval=np.nan)
        use=np.isfinite(fill)&(~np.isfinite(z)|((xx>=5.5)&(yy>=5.5)&(xx<10005.5)&(yy<10005.5)))
        z[use]=fill[use]
    return z
def acquire(keys):
    todo=list(dict.fromkeys(b for k in keys for b in blocks(k)))
    needed=[b for b in todo if not info(b)[0].exists()]
    size=sum(info(b)[2] for b in needed)
    free=shutil.disk_usage(B).free
    print('Cells, blocks, new blocks, bytes, free',len(keys),len(todo),len(needed),size,free,flush=True)
    if free<size+1_000_000_000:raise RuntimeError('Disk check')
    with ThreadPoolExecutor(6) as pool:list(pool.map(fetch,todo))
    rows=[]
    for b in todo:
        p,a,n=info(b)
        rows.append([p.name,url(b[0]),a,n,sha(p)])
    table(B/'checks'/('ranges-'+str(len(keys))+'.csv'),'block url byte_start bytes sha256',rows)
    for k in keys:
        z=raster(k)
        if not np.isfinite(z).all():print('DEM gaps',k,np.isnan(z).sum())
    print('Complete',flush=True)
if __name__=='__main__':acquire(pick(sys.argv[1:]))
