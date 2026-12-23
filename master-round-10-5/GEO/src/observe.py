"""Read the original local LAZ and R9 cropped windows. Cache only binned statistics and test points."""
from core import *
import laspy,datetime as dt,time,shutil,sys
from collections import defaultdict
def date(t):
    return (dt.datetime(1980,1,6,tzinfo=dt.timezone.utc)+dt.timedelta(seconds=float(t)+1e9-18)).isoformat()
def make():
    tic=time.monotonic()
    source=read(R/'out/sources.json')['tiles']
    raw=defaultdict(list);info={};times=defaultdict(set)
    want=set()
    for k in cells():
        i,j=map(int,k.split('_'))
        want.update((i+u)*1000+j+v for u in (-1,0,1) for v in (-1,0,1))
    assert shutil.disk_usage(B).free>1.2e9
    tmp=C/'stream'
    tmp.mkdir(exist_ok=True)
    def insert(e,n,z,cl,tile):
        use=(cl==2)|(cl==6)|(cl==17)|(cl==9)
        ix=(e//250).astype(int)*1000+(n//250).astype(int)
        for code in set(np.unique(ix))&want:
            k=f'{code//1000}_{code%1000}'
            select=use&(ix==code)
            if not select.any():continue
            w,s,_,_=bounds(k)
            data=np.column_stack([e[select]-w,n[select]-s,z[select],cl[select]]).astype('<f4')
            p=tmp/(k+'.bin')
            with p.open('ab' if k in raw else 'wb') as fd:data.tofile(fd)
            raw[k].append(tile)
    for p in sorted((R/'cache').glob('*.npy')):
        c,tile=p.stem.rsplit('-',1)
        m=read(p.with_suffix('.json'))
        assert m['sha256']==source[tile]['sha256'] and m['crop_sha256']==sha(p)
        assert m['crs']=='NAD83(2011) / New Jersey (ftUS) + NAVD88 height - Geoid18 (ftUS)'
        x,y,_=read(SEED)['centers'][c]
        q=np.load(p,mmap_mode='r')
        e,n=q[:,0].astype(float)+x,q[:,1].astype(float)+y
        assert (e>=m['source_min_ft'][0]*FT-.001).all() and (n<=m['source_max_ft'][1]*FT+.001).all()
        info[tile]=dict(file=str(p),sha256=sha(p),utc=m['utc'],crs=m['crs'],classes=dict(zip(*[a.tolist() for a in np.unique(q[:,3].astype(int),return_counts=True)])),metadata_sha256=sha(p.with_suffix('.json')))
        insert(e,n,q[:,2],q[:,3],tile)
    for tile in ('H8D8','I8C5','H8D12','I8C9'):
        src=source[tile];path=Path(src['source'])
        assert sha(path)==src['sha256']
        lo,hi=np.inf,-np.inf
        counts=np.zeros(256,dtype='int64')
        with laspy.open(path) as f:
            hdr=f.header
            assert hdr.parse_crs().sub_crs_list[0].to_epsg()==6527 and 'NAVD88 height - Geoid18 (ftUS)' in hdr.parse_crs().name
            assert int(hdr.global_encoding.gps_time_type)==1
            for a in f.chunk_iterator(650000):
                q=a[np.asarray(a.withheld)==0]
                if not len(q):continue
                lo=min(lo,q.gps_time.min());hi=max(hi,q.gps_time.max())
                counts+=np.bincount(q.classification,minlength=256)
                insert(np.asarray(q.x)*FT,np.asarray(q.y)*FT,np.asarray(q.z)*FT,q.classification,tile)
        info[tile]=dict(file=str(path),sha256=src['sha256'],utc=[date(lo),date(hi)],classes={int(i):int(counts[i]) for i in np.flatnonzero(counts)},crs=hdr.parse_crs().name)
        print(tile,date(lo),date(hi),flush=True)
    def process(k):
        p=tmp/(k+'.bin')
        q=np.fromfile(p,'<f4').reshape(-1,4)
        idx=(249-np.floor(q[:,1]).astype(int))*250+np.floor(q[:,0]).astype(int)
        assert idx.min()>=0 and idx.max()<62500
        bands=np.full((6,62500),np.nan,dtype='f4')
        test=np.empty((0,4),'f4')
        for j,cl in enumerate([2,6,17,9]):
            r=np.flatnonzero(q[:,3]==cl)
            if not len(r):continue
            ids=idx[r]
            if cl==2:
                # Reserve one raw return in ~1/19 cells with at least four shots. Exclude it from the terrain.
                eligible=(ids%19==7)&(np.bincount(ids)[ids]>=4)
                _,first=np.unique(ids[eligible],return_index=True)
                hold=np.flatnonzero(eligible)[first]
                test=q[r[hold]]
                r=np.delete(r,hold);ids=idx[r]
            z=q[r,2]
            order=np.lexsort((z,ids))
            key,start,n=np.unique(ids[order],return_index=True,return_counts=True)
            z=z[order]
            bands[j,key]=(z[start+(n-1)//2]+z[start+n//2])/2
            if cl==2:
                bands[4,key]=n
                bands[5,key]=z[start+n-1]-z[start]
        x=io.BytesIO()
        np.savez_compressed(x,bands=bands.reshape(-1,250,250),holdout=test)
        put(C/'obs'/(k+'.npz'),x.getvalue())
        p.unlink()
    for k in sorted(raw,key=lambda k:not bool(cells().get(k,{}).get('pilots'))):process(k)
    save(C/'observations.json',dict(sources=info,inputs={k:sorted(set(v)) for k,v in raw.items()},seconds=time.monotonic()-tic))
    print('Binned',len(raw),flush=True)
if __name__=='__main__':make()
