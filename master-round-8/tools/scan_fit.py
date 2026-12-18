"""Reapply F000 alignment from modeling/beck-hall/round-3, without editing the input scan."""
from site8 import *
import hashlib,struct

def scan_fit():
    folder=root/'master-round-6/field-2026-12-17'
    for r in rows(folder/'scans/geometry.csv'):
        fn=folder/'originals'/r['File']
        assert hashlib.file_digest(fn.open('rb'),'sha256').hexdigest()==r['sha256']
    raw=(folder/'originals/Beck.glb').read_bytes()
    n=struct.unpack_from('<I',raw,12)[0]
    doc=json.loads(raw[20:20+n])
    assert not any({'translation','scale','rotation','matrix'} & set(n) for n in doc['nodes'])
    a=doc['accessors'][doc['meshes'][0]['primitives'][0]['attributes']['POSITION']]
    b=doc['bufferViews'][a['bufferView']]
    p=np.ndarray((a['count'],3),'<f4',buffer=raw,offset=28+n+b.get('byteOffset',0)+a.get('byteOffset',0),strides=(b.get('byteStride',12),4))
    # Rigid triangle-scan coordinates from handoff. Only use solid clusters.
    S,D=(p[:,[0,2]]@frame(0,0,-61)[1]).T+[ [3.455],[6.885] ]
    H=p[:,1]+37.565
    origin=world('beck',0,0)
    axis=frames['beck'][1]
    centre=np.array([119.14924,579.05502])
    station=5.085+(centre-origin)@axis[0]
    v0=(centre-origin)@axis[1]
    results=[]
    for label,u,v,y in [('pot-left',.48,4.62,38.48),('pot-right',8.51,4.58,38.48),('basket-inner',8.85,5.54,38.80),('basket-outer',8.85,6.37,38.80)]:
        ok=((S-u)**2+(D-v)**2<.49**2)&(H>38.10)&(H<y)
        assert ok.sum()>100
        x,z=station-u,v+v0
        results.append(dict(feature=label,S=u,D=v,probes=int(ok.sum()),scan_H95=round(float(np.percentile(H[ok],95)),3),
         U=round(x,4),V=round(z,4),source='Beck.glb + IMG_0976-0977',note='estimated axis within return cluster, no independent survey'))
    write('beck-scan.csv',results)
    return [(r['U'],r['V']) for r in results]
