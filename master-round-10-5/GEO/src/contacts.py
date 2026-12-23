"""Read the exported meshes at one-metre-or-finer wall stations and compare prior evidence."""
from core import *
from heights import features
import shapely as sh, sample,sys
def heights(points,lod):
    x,y=points.T
    ids=(x//250).astype(int)*1000+(y//250).astype(int)
    z=np.full(len(x),np.nan)
    inside=sh.intersects_xy(sample.owner(),x,y)
    if inside.any():z[inside]=sample.r8().query(points[inside])
    for code in np.unique(ids[~inside]):
        use=(ids==code)&~inside
        m=sample.terrain(f'{code//1000}_{code%1000}',lod)
        if m:z[use]=m.query(points[use])
    return z
def fit():
    data=features()
    profiles={x['id']:x for x in read(O/'height-evidence.json')['profiles']}
    xy=[sh.get_coordinates(sh.segmentize(g.boundary,1)) for g,pr in data.values()]
    coords=np.vstack(xy)
    z0=heights(coords,0);z1=heights(coords,1)
    start=0;rows=[]
    for i,x in zip(data,xy):
        r=profiles[i];end=start+len(x)
        lo,near=z0[start:end],z1[start:end]
        start=end
        ok=np.isfinite(lo)&np.isfinite(near)
        levels=near[ok]
        d=levels-r['ground_m'] if r['ground_m'] is not None else []
        if len(d):a,b=np.min(d),np.max(d)
        else:a=b=None
        if len(levels):
            v=np.quantile(levels,[0,.1,.5,.9,1]).round(4).tolist()
            diff=round(float(np.max(abs(lo[ok]-levels))),4)
            low=x[ok][np.argmin(levels)];high=x[ok][np.argmax(levels)]
        else:
            v=[None]*5;diff=None;low=high=[None]*2
        rows.append([i,r['role'],len(x),int(ok.sum()),*v,*low,*high,r['ground_m'],
              None if a is None else round(float(-a),4),None if b is None else round(float(b),4),diff])
    table(O/'wall-support.csv','id role stations paired min_H p10_H median_H p90_H max_H min_E min_N max_E max_N proposed_ground_H base_above_low_m high_above_base_m max_lod_change_m',rows)
    print('Wall samples',len(coords),'unsupported',int((~np.isfinite(z1)).sum()),flush=True)

def reference():
    # The official read-only reference query restores the caller's cwd after its imports.
    root=M/'modeling/round-8'
    sys.path.insert(0,str(root))
    import ground as ref
    a=M/'modeling/student-center/round-6'
    source=[a/'contacts.csv',a/'stations.csv']
    check=[]
    for file in source:
        with file.open() as f:
            for r in csv.DictReader(f):
                if r['name'] in ('Street_opening_center','Plaza_opening_center') or (r.get('axis')=='center' and float(r['outward_m'])==0):
                    check.append((r['name'],float(r['E']),float(r['N'])))
    out=[]
    prior=read(R/'checks/livingston-release.json')['controls']
    for name,x,y in check:
        r8=ref.sample(x,y);z=sample.sample(x,y)
        assert z['H'] is not None and abs(r8['H']-z['H'])<.00001
        out.append([name,x,y,r8['mesh'],len(r8['hits']),r8['H'],prior[name]['lod0_m'],z['H'],round(z['H']-r8['H'],6)])
    table(B/'checks/livingston.csv','station E N reference_layer hits reference_H R9_lod0_H GEO_H difference_m',out)
    print('R8 references',len(out))
if __name__=='__main__':fit();reference()
