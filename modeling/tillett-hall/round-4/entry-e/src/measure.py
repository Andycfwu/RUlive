"""Reopen both building exports and actual site triangles, in ENH metres."""
from check import *
import sys
sys.path.append('../../../../master-round-5/tools')
import read_mesh as rd
R=Path('..')
F=Path('../../../../master-round-6/assets')
old,prior=load(R/'model.glb')
prefix='RUL_TILLETT_'
def sha(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
manifest=json.loads((F/'assembly.json').read_text())
master=Path('../../../../master-round-5/assets/RuLive-Master.glb')
expanded=F/'Livingston.glb'
digests={str(f):sha(f) for f in [master,expanded,R/'model.glb','model.glb']}
assert digests[str(master)]=='7d65ac3a8071b264e6275d6ec19f15f9a8d9d8ead3442aae6e1536f659527061' and digests[str(expanded)]==manifest['sha256']
assert digests[str(R/'model.glb')]=='db896fc0ae708fb26d85adb1f48e5fbeab4f16dd008cca3650830c8a173dfc8b'
def terrain_data(path):
    mats=[];tri=[]
    for name,mat,t in rd.load(path, lambda x:x.startswith(('Terrain /','Paths /','Streets /')) and 'Datum' not in x):
        t[:,:,:2]=t[:,:,:2]@np.array([[rd.c,-rd.s],[rd.s,rd.c]])+[155300,187845]
        t[:,:,:2]=t[:,:,:2].round(7)
        sel=((t[:,:,0].min(1)<155512)&(t[:,:,0].max(1)>155362)&(t[:,:,1].min(1)<187510)&(t[:,:,1].max(1)>187366))
        t=t[sel];t=t[abs(np.linalg.det(t[:,:2,:2]-t[:,2:,:2]))>1e-8]
        tri.extend(t);mats.extend([name]*len(t))
    arr=np.array(tri).reshape(-1,3,3)
    polys=sh.polygons(arr[:,:,:2])
    return arr,sh.STRtree(polys),np.array(mats),polys
def heights(site,pts):
    arr,tree,names,_=site
    pts=np.atleast_2d(pts)
    i,j=tree.query(sh.points(pts),predicate='intersects')
    h=np.full(len(pts),np.nan);lab=np.full(len(pts),'',dtype=object)
    if len(i):
        b=arr[j];st=np.linalg.solve((b[:,:2,:2]-b[:,2:,:2]).transpose(0,2,1),(pts[i]-b[:,2,:2])[...,None])[...,0]
        z=b[:,2,2]+(st*(b[:,:2,2]-b[:,2:,2])).sum(1)
        idx=z.argsort()
        h[i[idx]]=z[idx];lab[i[idx]]=names[j[idx]]
    return h,lab
r5=terrain_data(master)
fit=terrain_data(expanded)
def highest(t, xy):
    z = np.full(len(xy), -np.inf)
    if not t:
        return z
    a = real(np.concatenate(list(t.values())))
    u = a[:, :2, :2] - a[:, 2:, :2]
    a = a[abs(np.linalg.det(u)) > 1e-9]
    idx, j = sh.STRtree(sh.polygons(a[:, :, :2])).query(
        sh.points(xy), predicate="intersects"
    )
    b = a[j]
    st = np.linalg.solve(
        (b[:, :2, :2] - b[:, 2:, :2]).transpose(0, 2, 1),
        (xy[idx, :2] - b[:, 2, :2])[..., None],
    )[..., 0]
    np.maximum.at(z, idx, b[:, 2, 2] + (st * (b[:, :2, 2] - b[:, 2:, 2])).sum(1))
    return z


def summary(tag, name, err):
    h = err[np.isfinite(err)]
    stats = (
        [*np.percentile(h, [10, 50, 90]), np.percentile(abs(h), 90), max(abs(h))]
        if len(h)
        else []
    )
    return [
        tag,
        name,
        len(err),
        len(err) - len(h),
        int(sum(abs(h) < 0.2)),
        int(sum(abs(h) >= 0.2)),
        *[round(float(x), 4) for x in stats],
        *[""] * (5 - len(stats)),
    ]


def save(path, header, tab):
    with open(path, "w") as f:
        w = csv.writer(f)
        w.writerow(header.split())
        w.writerows(tab)
def compare():
    held={k:np.array_equal(prior[k],m[k]) for k in prior}
    changed=[k for k in held if not held[k]]
    print('Changed',changed)
    assert set(changed)<=set(prefix+k for k in ['Return','GroundReserve','Underside','WalkPosts','WalkBrick','Plaque53','Waffle','CapInfill','Cap','F024'])
    roof=[]
    a=c[np.char.startswith(codes,'R'),:3];labels=codes[np.char.startswith(codes,'R')]
    for tag,parts in [('prior',prior),('candidate',m)]:
        err=highest(parts,en(a[:,:2]))-a[:,2]
        for code in sorted(set(labels)):
            ix=labels==code
            roof.append(summary(tag,code,err[ix]))
            z=highest({k:t for k,t in parts.items() if k==prefix+code},en(a[ix,:2]))-a[ix,2]
            roof.append(summary(tag+'_piece',code,z))
    save('roof-check.csv','test patch n misses within_200mm outliers_on_hits p10 median p90 p90abs maxabs',roof)
    print('new fits',sum(r[4] for r in roof if r[0]=='candidate'))
    result=dict(hashes=digests,exact_position_triangles=held,primitives=sum(len(x['primitives']) for x in data['meshes']))
    query=rows('../../../round-6/4146-ground.csv')
    pts=np.array([[r['sample_E'],r['sample_N']] for r in query],float)
    oldh,_=heights(r5,pts);newh,names=heights(fit,pts)
    assert len(pts)==248 and np.isnan(oldh).all() and np.isfinite(newh).all()
    ref=[r for r in rows(Path('../../../../master-round-6-fit/assets/coverage.csv')) if r['ID']=='4146']
    delta=newh-[float(x['trial_H']) for x in ref];result['old_fit_delta_mm']=[float(x*1000) for x in [delta.min(),delta.max()]]
    save('approaches.csv','face along offset E N R5_H expanded_H surface local_band_H',[[r['v1'],r['along_m'],r['offset_m'],*pts[i],None,newh[i],names[i],r['near_H' if r['offset_m']=='1' else 'far_H']] for i,r in enumerate(query)])
    result['approach_hits']=[int(np.isfinite(z).sum()) for z in (oldh,newh)]
    ties=[]
    for r in rows('controls.csv'):
        if not r['E']:continue
        xy=np.array([r['E'],r['N']],float)
        h,lab=heights(fit,xy)
        ties.append([r['group'],r['feature'],*xy,r['test_H'],h[0],lab[0],round((h[0]-float(r['test_H']))*1000,2) if r['test_H'] else '',r['confidence_and_basis']])
    save('ties.csv','group role E N trial_H fit_H surface fit_minus_trial_mm confidence',ties)
    points=[];feet=[]
    for j,r in enumerate([i for i in rows(F/'contacts.csv') if i['feature']=='Tillett feet']):
        mesh=real(m[prefix+('TrialPosts' if j<2 else 'F024Base')])
        xy=np.array([r['E'],r['N']],float)
        z=mesh[(np.linalg.norm(mesh[:,:,:2]-xy,axis=2).max(1)<.65)&(np.ptp(mesh[:,:,2],axis=1)<1e-5)]
        toe=z[:,:,2].min();poly=sh.union_all(sh.polygons(z[z[:,0,2]==toe,:,:2]))
        ctr=np.array(poly.centroid.coords[0]);assert np.linalg.norm(ctr-xy)<.0001
        assert np.isnan(heights(r5,ctr)[0][0])
        corners=np.array(poly.exterior.coords[:-1]);ix=fit[1].query(poly,predicate='intersects')
        clipped=sh.intersection(fit[3][ix],poly)
        assert abs(sh.union_all(clipped).area-poly.area)<1e-7
        # Include each clipped triangle vertex, not just the centre and corners.
        vz=[];ids=[]
        for ind,sec in zip(ix,clipped):
            for pt in sh.get_coordinates(sec):
                vz.append([*pt,hit(fit[0][[ind]],pt)])
                ids.append(ind)
        assert all(z[-1]!=None for z in vz)
        hs=np.array(vz)[:,2]
        sample=np.vstack([ctr,corners,(corners+np.roll(corners,1,axis=0))/2])
        H,names=heights(fit,sample)
        assert abs(H[0]-float(r['terrain_H']))<.00001
        for typ,pt,h,lab in zip(['centre']+['corner']*4+['edge']*4,sample,H,names):
            points.append([j+1,typ,*pt,toe,h,round(1000*(h-toe),3),lab])
        for (e,n,z1),ind in zip(vz,ids):points.append([j+1,'clip'+str(ind),e,n,toe,z1,round(1000*(z1-toe),3),fit[2][ind]])
        head=hit(real(m[prefix+'Underside']),ctr)
        feet.append([j+1,*ctr,toe,head,len(ix),poly.area,H[0],hs.min(),hs.max(),*np.round((np.array([H[0],hs.min(),hs.max()])-toe)*1000,3),*np.round((toe-np.array([H[0],hs.max(),hs.min()]))*1000,3)])
    save('feet.csv','support E N toe_H soffit_H triangles area_m2 centre_H min_H max_H centre_mm min_mm max_mm toe_minus_site_mm least_mm greatest_mm',feet)
    save('foot-points.csv','support probe E N toe_H ground_H burial_mm surface',points)
    extra=[]
    for key in ['Plaque53','Signed','Metal','WalkDoor','WalkPosts']:
        tr=real(m[prefix+key])
        for h in np.unique(tr[:,:,2]):
            if h>36.46:continue
            q=tr[((tr[:,:,2]==h).all(1))&(np.cross(tr[:,1]-tr[:,0],tr[:,2]-tr[:,0])[:,2]<0)]
            if not len(q):continue
            for geom in sh.get_parts(sh.union_all(sh.polygons(q[:,:,:2]))):
                if geom.area < .082:continue
                pt=np.array([geom.centroid.coords[0],*geom.exterior.coords[:-1]])
                z,lab=heights(fit,pt)
                extra.append([key,*pt[0],h,geom.area,z[0],*np.round(1000*np.array([h-z[0],h-z.min(),h-z.max()]),2),lab[0]])
    save('new-contacts.csv','mesh E N underside_H area_m2 Round6_H centre_mm highest_clearance_mm lowest_clearance_mm surface',extra)
    for k in ['Cap','F024']:
        def above(parts):
            t=parts[prefix+k]
            return t[~np.all(np.isclose(t[:,:,1],4.91),axis=1)]
        assert np.array_equal(above(m),above(prior))
    Path('preservation.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':compare()
