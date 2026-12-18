"""Independent readback. Check the placed geometry, not just its input coordinates."""
from site8 import *
from scipy.spatial.transform import Rotation
import struct,hashlib

def readback():
    raw=(out/'Livingston.glb').read_bytes()
    assert hashlib.sha256(raw).hexdigest()==json.loads((out/'assembly.json').read_text())['sha256']
    n=struct.unpack_from('<I',raw,12)[0]
    doc=json.loads(raw[20:20+n])
    def arr(idx):
        a=doc['accessors'][idx];b=doc['bufferViews'][a['bufferView']]
        assert a['componentType']==5126
        return np.ndarray((a['count'],3),'<f4',buffer=raw,offset=28+n+b.get('byteOffset',0)+a.get('byteOffset',0),strides=(b.get('byteStride',12),4))
    data={}
    for i in doc['scenes'][0]['nodes']:
        parent=doc['nodes'][i]
        if not parent.get('extras',{}).get('outdoorTile'):continue
        assert set(parent).isdisjoint(['matrix','translation','scale','rotation'])
        for j in parent['children']:
            node=doc['nodes'][j];props=node['extras']
            pts=np.vstack([arr(p['attributes']['POSITION']) for p in doc['meshes'][node['mesh']]['primitives']])
            pts=Rotation.from_quat(node.get('rotation',[0,0,0,1])).apply(pts*node.get('scale',[1,1,1]))+node.get('translation',[0,0,0])
            data[props['outdoorId']]=(pts[:,[0,2,1]]*[1,-1,1]+[235,849,35],props['obstacles'])
    return data

def check(assets,f):
    coords=readback()
    previous={}
    axes=[]
    layers={}
    prior=[]
    for n,t in geom(lambda n:not n.startswith(('LIV-','Trees review','RUL_')),out/'Livingston.glb'):
        a=t.reshape(-1,3)
        if n not in layers:layers[n]=[0,np.full(3,np.inf),np.full(3,-np.inf)]
        entry=layers[n];entry[0]+=len(t);entry[1]=np.minimum(entry[1],a.min(0));entry[2]=np.maximum(entry[2],a.max(0))
        if n=='Site7 / beck Furnishings':beck=a
        if floor(n) or any(i in n for i in ['facade','skirt','Crowns','cut edge','Datum']):continue
        prior.append(a)
    write('layers.csv',[dict(mesh=n,triangles=t,floor=floor(n),minE=round(lo[0]+155000,3),minN=round(lo[1]+187000,3),maxE=round(hi[0]+155000,3),maxN=round(hi[1]+187000,3),low=round(lo[2],3),high=round(hi[2],3)) for n,(t,lo,hi) in sorted(layers.items())])
    old=cKDTree(np.vstack(prior))
    probes=[];solids=[];bodies=[]
    for a in assets:
        key=a['id'];q=np.array(a['xy']);H=a['H']
        if 'moveFrom' in a:
            assert np.min(np.linalg.norm(beck[:,:2]-a['moveFrom'][:2],axis=1))>.6
            pts=beck[np.linalg.norm(beck[:,:2]-q,axis=1)<.48]
            assert len(pts)==1098 and abs(pts[:,2].min()-H+.035)<.0001
            coords[key]=pts,[]
        pts,obs=coords[key]
        for x,z,X,Z,r,h,end in obs:
            bodies.append((key,sh.LineString([(x+235,849-z),(X+235,849-Z)]).buffer(r) if (x,z)!=(X,Z) else sh.Point(x+235,849-z).buffer(r),h+35,end+35))
        assert np.isfinite(pts).all()
        # Area-stamped finishes must follow the terrain independently at every vertex.
        if 'parts' in a:
            surface=pts if 'bed' not in a else pts[:3*len(a['parts']):]
            z,names=f.query(surface[:,:2])
            # Exported edge vertices round to float32. Search 0.1 mm either side only for exact edge misses.
            for i in np.where(~np.isfinite(z))[0]:
                yy,xx=np.mgrid[-1:2,-1:2]
                z[i]=np.max(f.query(surface[i,:2]+np.c_[xx.ravel(),yy.ravel()]*.0001)[0])
            delta=surface[:,2]-z
            valid=np.isfinite(delta)
            probes.append(dict(id=key,samples=len(surface),miss=int(sum(~valid)),below=int(np.sum(delta<-.003)),min_mm=round(min(delta[valid])*1000,3),max_mm=round(max(delta[valid])*1000,3)))
        else:
            if 'moveFrom' not in a:
                m=pts[pts[:,2]<H+.22]
                if len(m):
                    distances=old.query(m)[0]
                    solids.append((key,round(min(distances),4)))
    # Test conservative footprints, allowing segments of the same wall to join.
    for i,(name,g,h,H) in enumerate(bodies):
        for name1,g1,h1,H1 in bodies[:i]:
            if name!=name1 and H1>h and H>h1:assert not g.intersects(g1),(name,name1)
    write('finish-checks.csv',probes)
    bad=[r for r in probes if r['miss'] or r['below'] or r['max_mm']>14 or r['min_mm']<0]
    assert not bad,bad
    print('near prior objects',sorted(solids,key=lambda x:x[1])[:8])
    points=rows(out/'contacts.csv')
    result=[];worst=0
    for r in points:
        pt=xy(r);key=r['id'];a=next(k for k in assets if k['id']==key)
        z,n=f.sample(pt);assert np.isfinite(z)
        delta=(z-float(r['H']))*1000
        assert abs(delta)<1,(key,delta)
        verts=coords[key][0]
        near=verts[np.linalg.norm(verts[:,:2]-pt,axis=1)<(.38 if 'posts' in a else .09 if 'bed' in a else .07)]
        residual=1000*(np.min(near[:,2])-z) if len(near) else None
        if residual is not None:worst=max(worst,abs(residual))
        result.append(dict(**r,terrain_delta_mm=round(delta,3),foot_residual_mm=round(residual,3) if residual is not None else ''))
    write('readback.csv',result)
    assert not any(r['foot_residual_mm']=='' for r in result) and worst<10, worst
    print('probes',len(result),'worst mm',worst,'no vertex',Counter(r['id'][:7] for r in result if r['foot_residual_mm']==''))
    return old
if __name__=='__main__':
    check(json.loads((out/'scene.json').read_text())['items'],surface(out/'Livingston.glb'))
