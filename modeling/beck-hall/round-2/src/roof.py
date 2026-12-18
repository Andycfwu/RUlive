"""Compare highest visible returns and selected individual pieces at identical cell centres."""
from contact import *

prior = ROOT.parent/'round-1/model.glb'
assert sha(prior)=='a60b2a0e5d02367f9f329aca9d5fae90b176e16f48b05a7cd874170600bf8305'
models=[list(read(f,lambda n:True)) for f in (prior,ROOT/'model.glb')]
summaries=[]
detail=[]
def ray(mesh,pts,select=None):
    t=np.concatenate([a for n,m,a in mesh if not select or n[9:] in select])
    t=t[abs(np.linalg.det(t[:,:2,:2]-t[:,2:,:2]))>1e-8]
    i,j=sh.STRtree(sh.polygons(t[:,:,:2])).query(sh.points(pts),predicate='intersects')
    z=np.full(len(pts),-np.inf)
    if len(i):
        tri=t[j]
        abc=np.linalg.solve(np.concatenate([tri[:,:,:2],np.ones((len(i),3,1))],axis=2),tri[:,:,2,None])[:,:,0]
        np.maximum.at(z,i,(abc[:,:2]*pts[i]).sum(1)+abc[:,2])
    return z

def summary(k,kind,z,h):
    err=z-h
    a=err[np.isfinite(err)]
    vals=[*np.quantile(a,[0,.1,.5,.9,1]),np.quantile(abs(a),.9)] if len(a) else []
    row=[k,kind,len(h),len(a),len(h)-len(a),sum(abs(a)<.2),*[round(v,5) for v in vals],*['']*(6-len(vals))]
    summaries.append(row)
    print(*row)
    return row

expected=rows(TOP/'modeling/round-6/review/roof-patches.csv')
for level in levels[1:]:
    k=level['id']
    r=[a for a in cells if a['patch']==k]
    pts=uv(xy(r))
    h=np.array([float(a['H_NAVD88']) for a in r])
    tests={'R1 highest':ray(models[0],pts),'R2 highest':ray(models[1],pts)}
    if k=='R04':
        for piece in ['R04Frame','R04Backing']:
            tests[piece]=ray(models[1],pts,[piece])
    elif k=='R05':
        # Sensitivity test of a flat surface limited to the measured strip.
        # It is not exported and has no supports or assumed structure.
        tests['unmodeled']=np.full(len(h),-np.inf)
        tests['hypothetical flat H38.551']=np.full(len(h),38.551)
    else:
        tests[k]=ray(models[1],pts,[k])
        if k=='R03':tests['Fascia']=ray(models[1],pts,['Fascia'])
    for label,z in tests.items():
        row=summary(k,label,z,h)
        if label=='R1 highest':
            ref=next(q for q in expected if q['building']=='4145' and q['patch']==k)
            assert row[4:6]==[int(ref['no_hit']),int(ref['within_200_mm'])]
        for a,e,t in zip(r,z,h):
            detail.append([k,label,a['E'],a['N'],t,round(e,5) if np.isfinite(e) else '',round(e-t,5) if np.isfinite(e) else '','miss' if not np.isfinite(e) else 'outlier' if abs(e-t)>=.2 else 'in band'])
    if k=='R05':
        w=edge(18)
        print('F018 station from v19, outward',np.quantile((pts-w.p)@w.x,[0,1]),np.quantile((pts-w.p)@w.d,[0,1]))
        print('R05 inside GIS',sum(sh.contains_xy(plan,*pts.T)))
table('roof.csv','patch test cells hits misses within_200mm min_m p10_m median_m p90_m max_m p90_abs_m',summaries)
table('roof-cells.csv','patch test E N reference_H model_H delta_m result',detail)
