"""Sample the bytes in the exchange. No route, field accuracy or accessibility inference."""
from core import *
from collections import defaultdict
import time,sys,grid,dem,sample
import shapely as sh
import rasterio
from scipy.interpolate import LinearNDInterpolator
from scipy import ndimage as nd

def stats(v):
    a=np.asarray(v,dtype=float)
    a=a[np.isfinite(a)]
    if not len(a):return dict(n=0,p50=None,p95=None,maximum=None)
    return dict(n=len(a),p50=round(float(np.median(abs(a))),5),p95=round(float(np.percentile(abs(a),95)),5),
        maximum=round(float(max(abs(a))),5),bias_median=round(float(np.median(a)),5),over_25cm=int((abs(a)>.25).sum()))

def held_blocks(a,k):
    # Remove whole 4x4 patches. Reconstruct from measured cells alone, excluding DEM and R8.
    y,x=np.indices(a.shape)
    hide=(x//4*3+y//4*7)%19==0
    seen=np.isfinite(a)
    rim=(~hide)&seen&nd.binary_dilation(hide,np.ones((3,3),bool))
    keep=hide&seen
    if rim.sum()<12 or not keep.any():return np.empty(0)
    xi=np.argwhere(rim)
    if np.linalg.matrix_rank(xi-xi[0])<2:return np.empty(0)
    z=LinearNDInterpolator(xi,a[rim])(np.argwhere(keep))
    return (z-a[keep])[np.isfinite(z)]
def test(keys):
    tick=time.monotonic()
    results={};spikes=[];data=defaultdict(lambda:defaultdict(list))
    c=cells()
    obs=read(C/'observations.json')
    group=defaultdict(lambda:defaultdict(list))
    for k in keys:
        if c[k]['status']=='excluded':continue
        b=O/'cells'/k;meta=read(b/'source.json')
        assert meta['row']['bounds']==bounds(k)
        for name,h in meta['hashes'].items():
            path=b/name
            assert sha(path)==h
            with rasterio.open(path) as f:
                assert f.crs.to_epsg()==6526 and f.res==(1,1) and f.transform.e==-1 and list(f.bounds)==bounds(k)
                assert f.nodata==(255 if name=='mask.tif' else F) and 'NAVD88' in f.tags()['vertical']
        z,m=sample.grids(k)
        assert np.isfinite(z).all() and np.array_equal(z==F,(m==0)|(m==4))
        a=grid.obs(k)[0]
        assert np.array_equal(z[m==1],a[m==1])
        src=dem.raster(k)
        assert np.array_equal(z[m==2],src[m==2])
        w,s,e,n=bounds(k)
        report=results[k]={}
        dates={s[:4] for t in obs['inputs'].get(k,[]) for s in obs['sources'][t]['utc']}
        era=next(iter(dates)) if len(dates)==1 else 'mixed' if dates else 'DEM'
        def record(name,d):
            group[era][name].append(np.asarray(d,dtype='f4'))
            report[name]=stats(d)
            for campus in c[k]['campuses']+['unique']:
                data[campus][name].append(np.asarray(d,dtype='f4'))
        mask=np.isfinite(a)
        if mask.any():
            record('usgs_dem_minus_direct',src[mask]-a[mask])
            record('withheld_4m_patches',held_blocks(a,k))
            with np.load(C/'obs'/(k+'.npz')) as f:hold=f['holdout'].astype(float)
            q=hold[:,:2]+[w,s]
            ii=249-hold[:,1].astype(int);jj=hold[:,0].astype(int)
            record('median_minus_reserved_return',a[ii,jj]-hold[:,2])
            record('dem_minus_reserved_return',src[ii,jj]-hold[:,2])
            ok=~sh.intersects_xy(sample.owner(),*q.T)
            q=q[ok];hold=hold[ok]
        else:q=np.empty((0,2))
        # Systematic ~4% of all exterior raster cells, plus all withheld raw returns.
        rr,cc=np.indices(m.shape)
        i,j=np.where(((rr*7+cc*11)%23==0)&np.isin(m,(1,2,5)))
        points=np.c_[w+j+.5,n-i-.5]
        for lod in [0,1]:
            mesh=sample.terrain(k,lod)
            if not mesh:
                assert not len(i) and not len(q),(k,len(i),len(q))
                continue
            dz=mesh.query(points)-z[i,j]
            assert np.isfinite(dz).all(),(k,lod,'gap',int((~np.isfinite(dz)).sum()))
            record('lod%d_minus_raster'%lod,dz)
            if len(q):
                v=mesh.query(q)
                assert np.isfinite(v).all(),(k,lod,'return gap')
                record('lod%d_minus_reserved_return'%lod,v-hold[:,2])
            if len(dz):
                ix=np.argmax(abs(dz))
                spikes.append([k,lod,*points[ix],int(m[i[ix],j[ix]]),round(float(z[i[ix],j[ix]]),4),round(dz[ix],4)])
        if len(results)%60==0:print('Checked',len(results),flush=True)
    summary={c1:{k:stats(np.concatenate(v)) for k,v in sets.items()} for c1,sets in data.items()}
    epochs={n:{k:stats(np.concatenate(v)) for k,v in g.items()} for n,g in group.items()}
    save(B/'checks/residuals.json',dict(source_year_group=epochs,units='absolute metres except signed median bias',campuses=summary,tiles=results,seconds=time.monotonic()-tick))
    table(B/'checks/spikes.csv','key lod E N mask cell_H mesh_minus_cell_m',sorted(spikes,key=lambda a:-abs(a[-1])))
    print(summary['unique'],flush=True)
if __name__=='__main__':test(pick(sys.argv[1:]))
