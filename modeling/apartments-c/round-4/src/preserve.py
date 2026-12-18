"""Compare exported triangles, including material bindings, in street coordinates."""
from collections import Counter, defaultdict
from pathlib import Path
import json
from hostfit import triangles, surface, np

def collect(path):
    groups = defaultdict(Counter)
    for n,m,t in triangles(path):
        groups[n].update((m,f.tobytes()) for f in t)
    return groups

old, new = map(collect, ['../round-3/model.glb','model.glb'])
assert old.keys()<=new.keys()
changed = sorted(n for n in new if new[n] != old[n])
print('changed',changed)
assert not any(k.startswith(('RUL_C_West','RUL_C_Shoe','RUL_C_Door','RUL_C_Deck','RUL_C_Access','RUL_C_Coping')) for k in changed)
unchanged = sorted(set(old)-set(changed))
delta = {}
for n in changed:
    span = []
    for a,b in [(old,new),(new,old)]:
        t = np.array([np.frombuffer(f,dtype=float).reshape(3,3) for m,f in a[n]-b[n]])
        span.append(dict(minUVH=t.min((0,1)).tolist(),maxUVH=t.max((0,1)).tolist()) if len(t) else None)
    delta[n] = dict(removed=span[0],added=span[1])
for span in delta['RUL_C_Passages'].values():
    assert span['minUVH'][0]>150
for span in delta['RUL_C_Joyce'].values():
    assert span['minUVH'][0]>150
returns = {}
banks = {}
rows={42.02:[],45.26:[]}
overheads = []
for n,m,t in triangles('model.glb'):
    if n=='RUL_C_Passages' and m=='RUL_C_Glass':
        for label,v,expected in [('north',37.305,[86.286,91.301]),('south',29.495,[86.406,97.993])]:
            a=t[(abs(t[:,:,1]-v)<.0001).all(1)]
            bounds = [a[:,:,0].min(),a[:,:,0].max()]
            assert len(a)==2 and np.allclose(bounds,expected,rtol=0,atol=.001)
            returns[label]=bounds
    if n=='RUL_C_West' and m=='RUL_C_Gasket':
        a=t[(abs(t[:,:,2].max(1)-47.045)<.001)&(abs(t[:,:,2].min(1)-41.985)<.001)]
        for side,subset in [('garden',a[a[:,:,0].mean(1)<90]),('court',a[a[:,:,0].mean(1)>90])]:
            assert len(subset)==16
            banks[side]=sorted((subset[::2,:,1].max(1)+subset[::2,:,1].min(1))*.5)
    if n in ('RUL_C_West','RUL_C_Joyce') and m=='RUL_C_Silver':
        for h in rows:
            a=t[(abs(t[:,:,2]-h-.017)<1e-5).all(1)&(t[:,:,0].max(1)<87)]
            rows[h].extend((a[::2,:,1].max(1)+a[::2,:,1].min(1))*.5)
    overheads.append(t)
for h,row in rows.items():
    row.sort(reverse=True)
    assert len(row)==16 and row[4]>37.2 and row[5]<29.6
assert len(returns)==len(banks)==2
T=np.concatenate(overheads)
routes={}
for label,x,y,u,v,limit in [('garden',85,30,99,36.8,40.44),('street',152,-6,159.5,10,41.44)]:
    a=T[(T[:,:,0].max(1)>=x)&(T[:,:,0].min(1)<=u)&
        (T[:,:,1].max(1)>=y)&(T[:,:,1].min(1)<=v)&(T[:,:,2].min(1)>=limit)]
    ceiling=a[:,:,2].min()
    pts=np.array(np.meshgrid(np.linspace(x,u,int(np.ceil((u-x)*4))+1),
                             np.linspace(y,v,int(np.ceil((v-y)*4))+1))).reshape(2,-1).T
    h=surface(pts)
    assert np.isfinite(h).all() and ceiling-h.max()>3.8
    routes[label]=dict(bounds=[x,y,u,v],samples=len(h),lowestOverhead=ceiling,
                       highestGround=h.max(),sampledClearance=ceiling-h.max())
print(routes)
Path('preservation.json').write_text(json.dumps(dict(unchanged=unchanged,changed=delta,
    gardenRowsV=rows,glassReturnU=returns,lightCentersV=banks,routes=routes),indent=2)+'\n')
