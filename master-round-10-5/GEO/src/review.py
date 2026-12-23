"""Screen terrain for features that need an explicit surface or level choice."""
from core import *
import pyproj,shapely as sh,sample,grid,sys
from rasterio.features import rasterize
from rasterio.transform import from_origin
from rasterio.io import MemoryFile
from heights import features
def layers():
    sys.path.insert(0,str(M/'modeling/round-8'))
    import ground as official
    sf=sample.r8()
    records=[]
    # Exact sampled hits, including lower passage and court surfaces even in stacks.
    for name in sorted(set(sf.names)):
        if not any(x in name for x in ['terrace steps','court joints','Passage floor','Garden deck']):continue
        t=sf.t[sf.names==name]
        xy=t[:,:,:2].mean(axis=1)
        j,i,z=sf.hits(xy)
        hit=sf.names[i]==name
        highest=np.full(len(xy),-np.inf)
        np.maximum.at(highest,j[hit],z[hit])
        assert np.isfinite(highest).all()
        dz=[]
        for (e,n),h in zip(xy,highest):
            g=official.sample(e,n,layer=name)
            assert g['H'] is not None
            dz.append(h-g['H'])
        assert np.max(np.abs(dz))<.00001
        lo=np.full(len(xy),np.inf);hi=np.full(len(xy),-np.inf)
        np.minimum.at(lo,j,z);np.maximum.at(hi,j,z)
        records.append([name,len(xy),int(((hi-lo)>.01).sum()),*np.round(xy[(hi-lo).argmax()],6),
                        round(float(highest.min()),4),round(float(highest.max()),4),round(float(np.max(np.abs(dz))),7)])
    table(B/'checks/layers.csv','layer tests stacked_over_cm E N min_H max_H max_layer_error_m',records)
    print('Reference layer tests',sum(r[1] for r in records))
def screen():
    tr=pyproj.Transformer.from_crs(4326,6526,always_xy=True)
    regions=[(f['properties']['campuses'],sh.transform(sh.geometry.shape(f['geometry']),tr.transform,interleaved=False)) for f in read(REG/'campus-areas.geojson')['features']]
    c=features()
    bridges=[c[i][0] for i in ['8314','8315']]
    counts={k:np.zeros(6,'int64') for k in [*read(SEED)['centers'],'unique']}
    flags={1:'class 9 water',2:'class 17 bridge',4:'8314 or 8315 bridge footprint',8:'class 2 spread >= 0.75 m',
           16:'adjacent bare ground changes >= 0.50 m in 1 m',32:'R8 ownership at pixel centre',64:'no surface'}
    index={};totals=np.zeros(len(flags),'int64')
    gaps=[];rn=[]
    for k in pick([]):
        w,s,e,n=bounds(k);tf=from_origin(w,n,1,1)
        box=sh.box(w,s,e,n)
        def cover(shapes):
            return rasterize(shapes,(250,250),transform=tf).astype(bool) if shapes else np.zeros((250,250),bool)
        z,m=sample.grids(k);obs=grid.obs(k)
        inside=np.zeros_like(m,bool)
        for names,g in regions:
            if not box.intersects(g):continue
            loc=cover([g]);inside|=loc
            for name in names:counts[name]+=np.bincount(m[loc],minlength=6)
        counts['unique']+=np.bincount(m[inside],minlength=6)
        raw=grid.original(k,1)[0];mid=raw[1:-1,1:-1]
        step=np.maximum.reduce([abs(mid-q) for q in [raw[1:-1,2:],raw[1:-1,:-2],raw[2:,1:-1],raw[:-2,1:-1]]])
        masks=[np.isfinite(obs[3]),np.isfinite(obs[2]),cover([g for g in bridges if g.intersects(box)]),obs[5]>=.75,
               (step>=.5)&~np.isin(m,[3,4]),np.isin(m,[3,4]),np.isin(m,[0,4])]
        out=np.zeros((250,250),'u1')
        num=[]
        for bit,val in zip(flags,masks):
            out[val]|=bit;num.append(int(val.sum()))
        totals+=num
        p=O/'review'/(k+'.tif')
        with MemoryFile() as mem:
            with mem.open(driver='GTiff',width=250,height=250,count=1,crs='EPSG:6526',transform=tf,dtype='uint8',compress='deflate',nodata=255) as f:
                f.write(out,1);f.update_tags(flags=json.dumps(flags))
            put(p,mem.read())
        index[k]=dict(path=str(p.relative_to(O)),sha256=sha(p),counts=num)
        if masks[1].any():
            jj,ii=np.where(masks[1])
            q=obs[2,jj,ii]
            ground=obs[0,jj,ii]
            for a,b in enumerate(jj):
                u=ii[a]
                value=lambda h:round(float(h),4) if np.isfinite(h) and h!=F else None
                gaps.append([k,w+u+.5,n-b-.5,value(q[a]),value(ground[a]),value(z[b,u]),int(m[b,u]),value(q[a]-ground[a])])
        if np.isfinite(obs[0]).any():
            p2=C/'obs'/(k+'.npz')
            with np.load(p2) as f:hold=f['holdout'].astype(float)
            if len(hold):
                y=249-hold[:,1].astype(int);x=hold[:,0].astype(int)
                d=obs[0,y,x]-hold[:,2];a=np.argmax(abs(d))
                rn.append([k,w+hold[a,0],s+hold[a,1],hold[a,2],obs[0,y[a],x[a]],d[a],obs[5,y[a],x[a]]])
    table(O/'deck-returns.csv','key E N class17_H class2_H surface_cell_H mask deck_minus_class2_m',gaps)
    table(B/'checks/median-extrema.csv','key E N reserved_H direct_H delta_m spread_m',sorted(rn,key=lambda t:-abs(t[-2])))
    table(O/'planning-area.csv','campus centre_count unknown_m2 observed_m2 DEM_m2 R8_m2 cutouts_m2 transition_m2',[[n,a.sum(),*a] for n,a in counts.items()])
    save(O/'review.json',dict(flags=flags,counts=totals.tolist(),tiles=index,
        note='Bit flags can overlap. Zero means no flag detected at this scale. No access or clearance inference. Use exact R8 layers inside ownership.'))
    print('Review flags',totals)
if __name__=='__main__':layers();screen()
