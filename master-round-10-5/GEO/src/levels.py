"""Document level separations and localized grade failures without smoothing them away."""
from core import *
from collections import defaultdict
import sample,grid,shapely as sh
from heights import features,values,quant
from contacts import heights
from test_surface import stats
def run():
    old=R/'checks/review-stations.csv'
    targets={'3913':'Weeks','8322':'Davison','4152':'Lynton','3085':'Brower','8320':'Douglass Center'}
    rows=[]
    with old.open() as f:
        for r in csv.DictReader(f):
            i=r['nearest_REG']
            if i not in targets:continue
            e,n=float(r['E']),float(r['N'])
            h=float(r['median_H'])
            z0,z1=[sample.sample(e,n,lod=l)['H'] for l in [0,1]]
            v=values(np.array([e]),np.array([n]))[2][0]
            rows.append([i,targets[i],e,n,h,r['spread_m'],r['mesh_H'],r['mesh_minus_median_m'],
                         round(v,4) if np.isfinite(v) else None,round(z0,4),round(z1,4),round(z0-h,4),round(z1-h,4)])
    table(B/'checks/spike-review.csv','id feature E N R9_observed_H spread R9_mesh_H R9_difference R10_observed_H LOD0_H LOD1_H LOD0_minus_R9obs LOD1_minus_R9obs',rows)
    polys=features()
    levels=[]
    for i in ['8314','8315']:
        g=polys[i][0]
        rect=np.array(g.minimum_rotated_rectangle.exterior.coords)
        spans=np.linalg.norm(np.diff(rect,axis=0),axis=1)
        ends=(rect[1:]+rect[:-1])[spans<spans.mean()]/2
        a,b=ends[np.argsort(ends[:,0])]
        length=np.linalg.norm(b-a)
        for t in np.arange(0,length,1):
            e,n=a+(b-a)*min(1,(t+.5)/length)
            z,mask,ground,building,deck=values(np.array([e]),np.array([n]))[:,0]
            h=sample.sample(e,n)['H']
            levels.append([i,t,round(e,4),round(n,4),*[round(float(v),4) if np.isfinite(v) else None for v in [ground,building,deck,h]]])
    table(O/'bridge-sections.csv','id station_m E N class2_cell_H class6_cell_H class17_cell_H terrain_lod1_H',levels)
    ravine=read(R/'out/structures.json')['8314']
    save(O/'levels.json',dict(bridge_evidence=ravine,sha256=sha(R/'out/structures.json'),
        decision='Terrain only across water and bridge footprints. Keep both 8314 and 8315 out of building massing. A class 6 band in these bridge polygons is not a roof. Aggregate band differences cannot measure clearance.',
        protected='Use r8-floors.npz for stacked surfaces, stairs and passages. Preserve 4179 passage and keep removable R8 bridge study outside GEO.',
        grade='Use the separate two levels for Street and Plaza at 4160. Retain admission and accessibility holds.',missing_wall_stations=missing(polys)))
    rows=[];groups=defaultdict(list)
    for k,r in cells().items():
        if r['status']=='excluded':continue
        bands=grid.obs(k)
        if not np.isfinite(bands).any():continue
        w,s,e,n=bounds(k)
        z,m=sample.grids(k)
        for cl,arr in [('water9',bands[3]),('bridge17',bands[2]),('relief_1m',np.where(bands[5]>=1,bands[5],np.nan))]:
            i,j=np.where(np.isfinite(arr))
            if not len(i):continue
            rows.append([k,cl,len(i),w+min(j),n-1-max(i),w+max(j)+1,n-min(i),float(arr[i,j].min()),float(arr[i,j].max())])
        p=C/'obs'/(k+'.npz')
        with np.load(p) as f: a=f['holdout'].astype(float)
        if not len(a):continue
        xy=a[:,:2]+[w,s]
        outside=~sh.intersects_xy(sample.owner(),*xy.T)
        for l in [0,1]:
            mesh=sample.terrain(k,l)
            if not mesh or not outside.any():continue
            q=xy[outside]
            h=a[outside,2];model=mesh.query(q)
            j=np.argmax(abs(model-h))
            x,y=q[j]
            groups[l].append([k,l,x,y,h[j],model[j],model[j]-h[j],bands[5,int(n-y),int(x-w)]])
    table(O/'constraints.csv','key class cells west south east north low_m high_m',rows)
    table(B/'checks/return-extrema.csv','key lod E N reserved_H mesh_H delta_m cell_spread_m',
        sorted(sum(groups.values(),[]),key=lambda a:-abs(a[-2])))
def missing(polys):
    with (O/'wall-support.csv').open() as f:
        r=[a for a in csv.DictReader(f) if a['paired']!=a['stations']]
    out=[]
    for a in r:
        g=polys[a['id']][0]
        q=sh.get_coordinates(sh.segmentize(g.boundary,1))
        absent=q[~np.isfinite(heights(q,1))]
        out.append(dict(id=a['id'],count=len(absent),first_EN=absent[0].tolist(),reason='outside active REG' if a['id']=='9006' else 'reserved opening or absent triangle'))
    return out
if __name__=='__main__':
    run()
