"""Read-only Round 1 audit. Flag broad same-facing overlaps for inspection, including different grids."""
import csv,hashlib,json,struct,sys
from pathlib import Path
from collections import defaultdict, Counter
import numpy as np
import shapely as sh

def rows(p):
    with p.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def load(path,digest):
    raw=path.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==digest
    n=struct.unpack_from('<I',raw,12)[0]
    doc=json.loads(raw[20:20+n])
    def data(i):
        a=doc['accessors'][i]; b=doc['bufferViews'][a['bufferView']]
        dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a['componentType']])
        k={'VEC3':3,'SCALAR':1}[a['type']]
        return np.ndarray((a['count'],k),buffer=raw,dtype=dt,offset=28+n+b.get('byteOffset',0)+a.get('byteOffset',0),strides=(b.get('byteStride',k*dt.itemsize),dt.itemsize))
    tris=[]; tag=[]; mat=[]
    def visit(i,origin):
        node=doc['nodes'][i]
        assert not {'scale','matrix','rotation'}&node.keys()
        offset=origin+node.get('translation',[0.,0.,0.])
        if 'mesh' in node:
            for p in doc['meshes'][node['mesh']]['primitives']:
                xyz=data(p['attributes']['POSITION'])+offset
                if 'indices' in p:xyz=xyz[data(p['indices']).ravel()]
                tris.append(xyz.reshape(-1,3,3))
                tag.extend([node['name']]*(len(xyz)//3))
                mat.extend([doc['materials'][p['material']]['name']]*(len(xyz)//3))
        for j in node.get('children',[]):visit(j,offset)
    for i in doc['scenes'][0]['nodes']:visit(i,np.zeros(3))
    return np.vstack(tris),np.array(tag),np.array(mat)

def broad(t,tag,mat):
    c=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    norm=np.linalg.norm(c,axis=1)
    groups=defaultdict(list)
    for i in np.flatnonzero(norm>.00001):
        groups[tuple(np.rint(c[i]*1000/norm[i]).astype(int))].append(i)
    found=[]
    for indices in groups.values():
        if len(indices)<2 or norm[indices].sum()<1:continue
        v=c[indices].sum(0); v/=np.linalg.norm(v)
        p=np.cross(v,np.eye(3)[np.argmin(abs(v))]);p/=np.linalg.norm(p)
        a,b=p,np.cross(v,p)
        depth=t[indices]@v
        # Every vertex in a group must lie within 0.25 mm of the first plane.
        seq=np.argsort(depth.mean(1));ordered=np.array(indices)[seq]
        d=depth[seq]
        j=0
        while j<len(ordered):
            start=j
            z=d[j].mean();j+=1
            while j<len(ordered) and abs(d[j].mean()-z)<.00025:j+=1
            ids=ordered[start:j][(abs(d[start:j]-z)<.00025).all(1)]
            if len(ids)<2 or norm[ids].sum()<1:continue
            shapes=sh.polygons(t[ids]@np.stack([a,b],1))
            i,k=sh.STRtree(shapes).query(shapes)
            unique=i<k;i,k=i[unique],k[unique]
            if not len(i):continue
            inter=sh.intersection(shapes[i],shapes[k])
            ar=sh.area(inter)
            valid=ar>1e-6
            if ar[valid].sum()<.5:continue
            overlap=float(sh.union_all(inter[valid]).area)
            if overlap<.5:continue
            pairs=Counter()
            for u,w,area in zip(ids[i[valid]],ids[k[valid]],ar[valid]):
                pair=' / '.join(sorted([tag[h]+' ('+mat[h]+')' for h in (u,w)]))
                pairs[pair]+=float(area)
            found.append(dict(overlap_m2=round(overlap,4),normal=v.round(5).tolist(),plane_m=round(float(z),6),
                largest_pairs_m2={key:round(ar,4) for key,ar in pairs.most_common(6)}))
    return sorted(found,key=lambda a:-a['overlap_m2'])

def ref(path,text):
    return text if '://' in text else str((path/text).resolve())

f=Path('model.glb')
digest=hashlib.sha256(f.read_bytes()).hexdigest()
t,tag,mat=load(f,digest)
packet=Path('../../../research/livingston/4145/sources')
prior=rows(packet/'sources.csv')
by_id={r['source_id']:r for r in rows(Path('sources.csv'))} if Path('sources.csv').exists() else {}
print(json.dumps(dict(sha256=digest,broad_overlaps=broad(t,tag,mat),unmatched=[r['source_id'] for r in prior if r['source_id'] not in by_id or ref(packet,r['url_or_path'])!=ref(f.parent,by_id[r['source_id']]['url_or_path'])]),indent=2))
