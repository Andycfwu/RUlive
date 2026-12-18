"""Two-export evidence and regression tests. No third-party mesh loader or saved imagery."""
from readglb import *
import shapely as sh
import hashlib
prior=R.parent/'round-2'
old=decode(prior/'model.glb')[1];new=decode(R/'model.glb')[1]
assert hashlib.sha256((prior/'model.glb').read_bytes()).hexdigest()=='bc43e2848f71387cfade0687a0bf364322557ee750a0c611ae3630da30bc8c43'
exact=sorted(k for k in old if np.array_equal(old[k],new[k]))
assert all(k in exact for k in ['Roof','Underside','Recess','Lobby_Braces','Recess_Lights']+[f'Incline_{i:02}' for i in range(1,11)]+[f'Monitor_R{i:02}' for i in range(3,10)])
same_files=[f for f in ['contacts.csv','road.csv','supports.csv','roof.json','anchors.csv','inclines.csv','support_checks.csv','contact_checks.csv'] if (prior/f).read_bytes()==(R/f).read_bytes()]
assert all(f in same_files for f in ['road.csv','supports.csv','contacts.csv','roof.json'])
measures=[]
for version,p in [('before',old),('after',new)]:
    for name,d in [('glass',0),('vertical face',.042),('horizontal face',.052),('intermediate',.017)]:
        t=p['F000'];t=t[np.all(abs(t[:,:,0]-(W+d))<.0001,axis=1)]
        polygons=sh.polygons(t[:,:,1:]);union=sh.union_all(polygons)
        total=sum(sh.area(polygons));assert len(t)>0 and union.area>0
        measures.append([version,name,d,len(t),total,union.area,total/union.area,*union.bounds])
        if version=='after':
            assert abs(total/union.area-1)<.00001
            if name=='glass':
                assert np.allclose(union.bounds,[0,NOTCH,D,ROOF-.08],atol=2e-5,rtol=0)
                assert abs(total-D*(ROOF-.08-NOTCH))<.002
table('pane-coverage.csv','version surface depth triangles sum_m2 union_m2 ratio Ymin Hmin Ymax Hmax',measures)
# Min/max projection of the entire member including the collar. Positive = clear.
sens=[]
for i in range(1,11):
    t=np.vstack([d for k,d in new.items() if k in (f'Incline_{i:02}',f'Sleeve_{i:02}')])[:,:,0]
    for move in [-.25,0,.10,.15,.16,.2,.25,.48,.49,.5,1,1.5,2]:
        lo,hi=ROAD[0]-move,ROAD[1]+move
        gap=max(lo-t.max(),t.min()-hi)
        sens.append([i,'NW' if i<=8 else 'SE',move,lo if i<=8 else hi,t.min(),t.max(),gap,'clear' if gap>0 else 'touch or cross'])
table('road-edges.csv','support side outward_shift_m edge_X member_min_X member_max_X lateral_margin_m result',sens)
# Compute at each original cell center. A strip may hit the main roof while missing the intended raised part.
def highest(t,q):
    h=np.full(len(q),np.nan)
    a=t[:,0];b=t[:,1]-a;c=t[:,2]-a
    det=b[:,0]*c[:,1]-c[:,0]*b[:,1]
    sel=(abs(det)>1e-8)&(np.max(t[:,:,2],axis=1)>0.0)
    for k in np.nonzero(sel)[0]:
        lo=t[k].min(axis=0);hi=t[k].max(axis=0)
        ix=np.nonzero((q[:,0]>=lo[0]-1e-6)&(q[:,0]<=hi[0]+1e-6)&(q[:,1]>=lo[1]-1e-6)&(q[:,1]<=hi[1]+1e-6))[0]
        if not len(ix):continue
        x,y=(q[ix,:2]-a[k,:2]).T
        u=(x*c[k,1]-y*c[k,0])/det[k];v=(y*b[k,0]-x*b[k,1])/det[k]
        keep=(u>=-1e-6)&(v>=-1e-6)&(u+v<=1.000001)
        h[ix[keep]]=np.fmax(h[ix[keep]],(a[k,2]+b[k,2]*u+c[k,2]*v)[keep])
    return h
reports=[];r02={};sample_rows=[]
for version,p in [('before',old),('after',new)]:
    alltri=np.vstack(list(p.values()))
    q=samples(lambda r:r['patch'].startswith('R'))
    ids=np.array([r['patch'] for r in cells if r['patch'].startswith('R')])
    z=highest(alltri,q)
    for i in range(1,12):
        key=f'R{i:02}';mask=ids==key;pts=q[mask]
        if i==1:t=p['Roof'][np.max(abs(p['Roof'][:,:,2]-ROOF),axis=1)<1e-4]
        elif 3<=i<=9:
            t=p['Monitor_'+key];t=t[np.all(t[:,:,2]>66,axis=1)&(np.max(np.ptp(t[:,:,:2],axis=1),axis=1)>2)]
        elif i==2:t=p['Trim_R02']
        else:
            t=p['Roof_Upstands'];height={2:62.786,10:62.829,11:64.095}[i]
            t=t[np.max(abs(t[:,:,2]-height),axis=1)<1e-4]
        piece=highest(t,pts)
        for test,top in [('highest',z[mask]),('intended',piece)]:
            d=top-pts[:,2];dz=d[np.isfinite(d)]
            assert len(dz)
            reports.append([version,key,test,len(d),len(dz),len(d)-len(dz),sum(abs(dz)<=.2),sum(abs(dz)>.2),
                          *np.round([*np.percentile(dz,[10,50,90]),np.percentile(abs(dz),90),max(abs(dz))],5)])
            if i==2:r02[version+test]=d
        if i==2:r02['pts']=pts
table('patches.csv','version patch test cells hits misses within_20cm hit_outside_20cm p10_m median_m p90_m p90_abs_m max_abs_m',reports)
def val(a):return round(a,5) if np.isfinite(a) else ''
for i,(x,y,h) in enumerate(r02['pts']):
    ds=[r02[v+t][i] for v in ['before','after'] for t in ['highest','intended']]
    sample_rows.append([*position(x,y,h),*map(val,ds),abs(ds[0])>.2,abs(ds[2])>.2])
table('r02-cells.csv','X Y E N H prior_top_dH prior_trim_dH new_top_dH new_trim_dH prior_outlier new_outlier',sample_rows)
assert sum(abs(r02['beforehighest'])>.2)==33
label=new['Lettering'].reshape(-1,3)
rep=dict(identical_triangle_arrays=exact,identical_control_files=same_files,letter_min=label.min(0).tolist(),letter_max=label.max(0).tolist(),
         sign_rear_clearance_to_recessed_glass_m=45.35-label[:,1].max(),sign_clearance_over_canopy_m=label[:,2].min()-39.64,
         old_outliers_fixed=int(sum((abs(r02['beforehighest'])>.2)&(abs(r02['afterhighest'])<=.2))))
(R/'preservation.json').write_text(json.dumps(rep,indent=2)+'\n')
# Compare only subassemblies expected to stay in place, including those sharing
# a joined object with modified trim. Match the physical envelope after export.
def selected(t,mask):
    s=t[mask]
    assert len(s)
    return np.sort(s.reshape(-1,3),axis=0)
limits=[]
for a,b,z,h in [(56.9,64.8,36.8,42.24),(45,57.1,52.09,54.86)]:
    def fins(parts):
        t=parts['F005_006'];v=t.mean(axis=1)
        return selected(t,(v[:,0]>K+.06)&(v[:,1]>a-.05)&(v[:,1]<b+.05)&(v[:,2]>z-.05)&(v[:,2]<h+.05))
    u,v=fins(old),fins(new)
    delta=abs(u-v).max()
    assert delta<.0001
    limits.append([a,b,z,h,len(u)//3,delta])
table('louver-check.csv','Ystart Yend Hlow Hhigh projecting_triangles max_sorted_coord_difference_m',limits)
# Camera-level changes at the entry should never relocate an opening.
for stage in (old,new):
    for key,x,y,dx,dy,width,h in doors:
        t=stage['Lobby_Entry' if dx else 'Beck_Recess']
        for side in [-1,1]:
            u=x+dx*width*side/2;v=y+dy*width*side/2
            corner=[u+dy*.09+dx*.046*side,v-dx*.09+dy*.046*side,h]
            assert np.linalg.norm(t.reshape(-1,3)-corner,axis=1).min()<.0001
