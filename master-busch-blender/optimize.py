"""Remove unused Blender tangents and repair zero vectors on clipped slivers."""
from pathlib import Path
import struct,json,numpy as np
raw=Path('cache/model.glb').read_bytes()
i=20+struct.unpack_from('<I',raw,12)[0];src=bytearray(raw[i+8:])
j=json.loads(raw[20:i])
acc=j['accessors'];views=j['bufferViews']
def values(i,n):
 a=acc[i];b=views[a['bufferView']]
 assert 'byteStride' not in b
 return np.frombuffer(src,'<f',a['count']*n,b.get('byteOffset',0)+a.get('byteOffset',0)).reshape((-1,n))
used=set()
for m in j['meshes']:
 for p in m['primitives']:
  attrs=p['attributes']
  if 'TANGENT' in attrs:
   if 'normalTexture' not in j['materials'][p['material']]:del attrs['TANGENT']
   else:
    t=values(attrs['TANGENT'],4)
    invalid=np.linalg.norm(t[:,:3],axis=1)<.1
    if invalid.any():
     n=values(attrs['NORMAL'],3)[invalid]
     axes=np.eye(3)[np.argmin(np.abs(n),axis=1)]
     u=np.cross(n,axes);t[invalid,:3]=u/np.linalg.norm(u,axis=1)[:,None]
  used.update(attrs.values());used.add(p['indices'])
lookup={old:i for i,old in enumerate(sorted(used))}
j['accessors']=[acc[i] for i in sorted(used)]
for m in j['meshes']:
 for p in m['primitives']:
  p['indices']=lookup[p['indices']]
  p['attributes']={k:lookup[v] for k,v in p['attributes'].items()}
payload=bytearray();j['bufferViews']=[];moved={}
for entry in j['accessors']+j['images']:
 k=entry['bufferView']
 if k not in moved:
  b=views[k];i=b.get('byteOffset',0);moved[k]=len(j['bufferViews'])
  j['bufferViews'].append(dict(b,byteOffset=len(payload)))
  payload.extend(src[i:i+b['byteLength']]);payload.extend(bytes(-len(payload)%4))
 entry['bufferView']=moved[k]
j['buffers'][0]['byteLength']=len(payload)
head=json.dumps(j,separators=(',',':')).encode();head+=b' '*(-len(head)%4)
Path('cache/optimized.glb').write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(head)+len(payload),len(head),b'JSON')+head+struct.pack('<I4s',len(payload),b'BIN\0')+payload)
