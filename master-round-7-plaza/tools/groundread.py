import numpy as np, json, struct
def glb(path,accept):
 raw=path.read_bytes()
 n=struct.unpack_from('<I',raw,12)[0];d=json.loads(raw[20:20+n])
 def arr(i):
  a=d['accessors'][i]; b=d['bufferViews'][a['bufferView']]
  t=np.dtype({5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}[a['componentType']])
  k={'SCALAR':1,'VEC3':3,'VEC2':2,'VEC4':4}[a['type']]
  return np.ndarray((a['count'],k),dtype=t,buffer=raw,offset=28+n+b.get('byteOffset',0)+a.get('byteOffset',0),strides=(b.get('byteStride',k*t.itemsize),t.itemsize))
 for node in d['nodes']:
  name=node['name']
  if not accept(name) or 'mesh' not in node:continue
  assert not set(node)&{'matrix','scale','rotation'}
  for p in d['meshes'][node['mesh']]['primitives']:
   yield name,{k:arr(v).astype(float) for k,v in p['attributes'].items()},arr(p['indices']).reshape(-1,3)
