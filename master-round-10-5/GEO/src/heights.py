from core import *
import shapely as sh,pyproj,grid,sample
from collections import Counter
def features():
    tr=pyproj.Transformer.from_crs(4326,6526,always_xy=True)
    reg=read(REG/'buildings.geojson')
    return {f['id']:(sh.transform(sh.geometry.shape(f['geometry']),tr.transform,interleaved=False),f['properties']) for f in reg['features']}
def values(E,N):
    a=np.full((5,len(E)),np.nan)
    u=(E//250).astype(int)*1000+(N//250).astype(int)
    for m in np.unique(u):
        k=f'{m//1000}_{m%1000}'
        data=sample.grids(k)
        if data is None:continue
        t=u==m
        j=np.floor(E[t]).astype(int)%250;i=249-np.floor(N[t]).astype(int)%250
        z,mask=data
        a[0,t]=np.where(z[i,j]!=F,z[i,j],np.nan)
        a[1,t]=mask[i,j]
        a[2:,t]=grid.obs(k)[:3,i,j]
    return a
def quant(z):
    z=z[np.isfinite(z)]
    return np.round(np.percentile(z,[10,25,50,75,90]),3).tolist() if len(z) else []
def build():
    records=features()
    with (REG/'catalog.csv').open() as f:cat={r['id']:r for r in csv.DictReader(f)}
    with (REG/'delta.csv').open() as f:revised={r['id'] for r in csv.DictReader(f) if r['geometry_changed']=='True'}
    prior={r['id']:r for r in read(R/'out/height-evidence.json')['profiles']}
    geoms=[p for p,v in records.values()]
    tree=sh.STRtree(geoms)
    out=[];evidence=[];contacts=[]
    for idx,(i,(g,pr)) in enumerate(records.items()):
        name=pr['name'];role=cat[i]['role']
        small=g.area<100
        ring=g.buffer(6).difference(g.buffer(1))
        others=[geoms[j] for j in tree.query(ring) if j!=idx]
        if others:ring=ring.difference(sh.union_all(others).buffer(.5))
        w,s,b,n=g.bounds
        x,y=np.meshgrid(np.arange(np.floor(w)-6,np.ceil(b)+6)+.5,np.arange(np.floor(s)-6,np.ceil(n)+6)+.5)
        x=x.ravel();y=y.ravel()
        inring=sh.contains_xy(ring,x,y)
        inside=g.buffer(-.5 if small else -1.25)
        core=sh.contains_xy(inside,x,y)
        z,mask,direct,roof,deck=values(x,y)
        valid=inring&np.isfinite(z)
        levels=quant(z[valid])
        ground=levels[2] if valid.sum()>=max(10,ring.area*.35) else None
        roof=roof[core&np.isfinite(roof)]
        rq=quant(roof)
        how='REG ring '+','.join(sample.MASK[int(m)] for m in np.unique(mask[valid]))
        flags=[]
        rh=None
        if ground is not None and len(roof)>=max(6,inside.area*.2) and rq[3]>ground+2:
            band=roof[abs(roof-rq[3])<=.50]
            rh=round(float(np.median(band)),3) if len(band)>=max(5,len(roof)*.05) else rq[3]
            how+=' + class6'
        if i in prior and prior[i]['roof_m'] is not None and i not in revised:
            rh=prior[i]['roof_m']
            how+=' + R9 inset roof'
        if role=='hold' or 'bridge' in name.lower() or i=='9014':
            flags.append('REG hold or non-building')
            rh=None
            if 'bridge' in name.lower() or i in ('9014','9006','8880'):ground=None
        if 'parking deck' in name.lower():
            rh=None;flags.append('deck levels')
        if levels and levels[-1]-levels[0]>.75:flags.append('variable grade')
        if rq and rq[-1]-rq[0]>1.5:flags.append('roof relief')
        if np.isfinite(deck[core]).any():flags.append('class17 in footprint')
        if np.isfinite(direct[core]).sum()>max(5,core.sum()*.02):flags.append('interior ground / passage review')
        if rh is None:
            flags.append('roof withheld')
            how=how.split(' + ')[0]
        if ground is None:flags.append('ground withheld')
        if i=='4179':flags.append('preserve passage floor')
        if i=='4160':flags.append('street and plaza levels separate')
        if i in ('4152','3913','8322','8320'):flags.append('steep or stepped edge')
        perimeter=sh.get_coordinates(sh.segmentize(g.boundary,1))
        h,m,*_=values(*perimeter.T)
        qs=quant(h)
        contacts.append([i,len(h),int(np.isfinite(h).sum()),int((m==3).sum()),int((m==1).sum()),
            round(float(np.nanmin(h)),3) if qs else '',round(float(np.nanmax(h)),3) if qs else '',ground,
            round(float(np.nanmax(abs(h-ground))),3) if qs and ground is not None else '', ' | '.join(flags)])
        detail=dict(id=i,name=name,role=role,campus=pr['campus'],area_m2=round(g.area,2),
            ring_cells=int(valid.sum()),ring_mask_counts=dict(Counter(map(int,mask[valid]))),ring_H=levels,wall_H=qs,
            roof_class6_cells=len(roof),roof_H=rq,ground_inside=int(np.isfinite(direct[core]).sum()),
            ground_m=ground,roof_m=rh,flags=flags)
        evidence.append(detail)
        out.append([i,ground,rh,'inferred' if ground is not None else 'unknown',how+' | '+i+' | '+' | '.join(flags)])
    save(O/'height-evidence.json',dict(inputs={str(p):sha(p) for p in [REG/'buildings.geojson',REG/'catalog.csv',REG/'delta.csv',R/'out/height-evidence.json',O/'tiles.json']},
        quantiles=[10,25,50,75,90],profiles=evidence))
    table(O/'contacts.csv','id boundary_samples valid r8 class2 minimum_H maximum_H representative_H max_abs_difference_m review',contacts)
    table(O/'heights.csv','id ground_m roof_m confidence source',out)
    print('IDs ground roof',len(out),sum(r[1]!=None for r in out),sum(r[2]!=None for r in out),flush=True)
if __name__=='__main__':build()
