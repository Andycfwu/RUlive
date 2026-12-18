"""Independent inspection of serialized rear surfaces. No model generator imports."""
from pathlib import Path
from hashlib import sha256
import json,numpy as np
from overlap import load,broad
from read_mesh import load as street
from checks_front import ray

result={}
def read(path):
    return json.loads(Path(path).read_text())
for folder in ['../round-4','.']:
    f=Path(folder)/'model.glb'
    digest=sha256(f.read_bytes()).hexdigest()
    result[folder]=dict(sha=digest,overlap=broad(*load(f,digest)))
from collections import Counter
# Compare areas, not drift in least-squares normal rounding.
def signatures(k):
    return Counter((row['overlap_m2'],tuple(sorted(row['largest_pairs_m2'].items()))) for row in result[k]['overlap'])
result['sameBroadPairs']=signatures('.')==signatures('../round-4')
assert Path('thresholds.csv').read_bytes()==Path('../round-4/thresholds.csv').read_bytes()
a,b=[read(k+'contacts.json') for k in ['../round-4/','']]
for side,v in b['buildings'].items():
    for field in ['doors','under_canopy_min_m']:
        assert v[field]==a['buildings'][side][field]
old,now=read('../round-4/geometry.json')['elevations'],read('geometry.json')['elevations']
for key,v in old.items():
    for field,x in v.items():
        y=now[key][field]
        assert x==(y[:len(x)] if field=='windows' else y)
t={(n.split('_')[-1],m):f for n,m,f in street('model.glb',lambda n:n.startswith('RUL_B_Rear_'))}
for side,v in now.items():
    x=v['origin']
    sign=1 if side=='Parking' else -1
    canopy=t[side,'B_Cap']
    bounds=canopy[(np.abs(canopy[:,:,0]-x).max(1)<v['main']['canopyWidth']/2+.01)&
        (abs(canopy[:,:,2]-v['main']['top']).max(1)<.00002)]
    assert len(bounds)>0
    u,p,h=bounds.reshape(-1,3).T
    wall=v['wallV']+(u-x)*(.026298/47.119004 if sign==1 else -.001749)
    front=np.max(sign*(p-wall))
    assert abs(front-v['main']['projection'])<1.e-5 and abs(np.ptp(u)-v['main']['canopyWidth'])<1.e-5
    result[side]=dict(width=float(np.ptp(u)),projection=float(front),H=float(h.mean()))
def check(side,x,h,lo,hi):
    hits=[m for (s,m),pts in t.items() if side==s and ray(pts,x,h,lo,hi).any()]
    assert hits==['B_ResidentialGlass'], (side,x,h,hits)
for h in [44.44,45.22,46.36]:
    for x in [-20.54,-19.30,-18.11]:check('Court',x,h,38.88,39.05)
for i in range(5):
    for x in [18.48,19.62,20.91,21.91]:check('Parking',x,43.18+i*3.22,55.27,55.49)
result['outerGlassRays']=29
result['shades']=[]
for side,levels in [('Parking',[45.331,48.551,51.771,58.211]),('Court',[44.88])]:
    for z in levels:
        p=t[side,'B_Cap']
        sel=p[abs(p[:,:,2]-z-.013).max(1)<.00002]
        assert len(sel)==6,(side,z,len(sel))
        result['shades'].append([side,z,len(sel)//2])
result['thresholds_same']=True
Path('fit.json').write_text(json.dumps(result,indent=2)+'\n')
print([(f,len(result[f]['overlap'])) for f in ['../round-4','.']])
