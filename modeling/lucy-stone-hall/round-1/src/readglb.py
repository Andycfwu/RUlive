from controls import *
import struct
def decode(file):
    data=file.read_bytes()
    l=struct.unpack_from('<I',data,12)[0]
    doc=json.loads(data[20:20+l])
    def read(i):
        ac=doc['accessors'][i];v=doc['bufferViews'][ac['bufferView']]
        size={'VEC3':3,'SCALAR':1}[ac['type']]
        assert 'byteStride' not in v
        return np.frombuffer(data,dtype={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[ac['componentType']],
                 offset=28+l+v.get('byteOffset',0)+ac.get('byteOffset',0),count=ac['count']*size).reshape((-1,size))
    root,=doc['scenes'][doc['scene']]['nodes']
    node=doc['nodes'][root]
    assert node['name']=='RUL_LSH' and not any(k in node for k in ('translation','rotation','scale','matrix'))
    parts={}
    for idx in node['children']:
        n=doc['nodes'][idx]
        assert not any(k in n for k in ('rotation','scale','matrix','children'))
        t=[]
        for prim in doc['meshes'][n['mesh']]['primitives']:
            pos=read(prim['attributes']['POSITION'])+np.array(n.get('translation',[0.,0.,0.]))
            assert np.isfinite(pos).all()
            normal=read(prim['attributes']['NORMAL'])
            assert np.max(abs(np.linalg.norm(normal,axis=1)-1))<1e-5
            tri=read(prim['indices']).reshape(-1,3)
            t.append(local(pos)[tri])
        parts[n['name'][8:]]=np.vstack(t)
    return doc,parts
