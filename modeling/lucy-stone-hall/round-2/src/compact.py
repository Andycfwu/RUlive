"""Drop unused UV streams and repack the single embedded GLB buffer."""
import json,struct
def compact(file):
 raw=file.read_bytes()
 n=struct.unpack_from('<I',raw,12)[0];d=json.loads(raw[20:20+n])
 data=raw[28+n:];assert len(d['buffers'])==1
 refs=[]
 for mesh in d['meshes']:
  for p in mesh['primitives']:
   if 'baseColorTexture' not in d['materials'][p['material']]['pbrMetallicRoughness']:
    p['attributes'].pop('TEXCOORD_0',None)
   refs.append((p,'indices'))
   refs.extend((p['attributes'],k) for k in p['attributes'])
 def reorder(k,refs):
  keys=sorted(set(x[i] for x,i in refs));d[k]=[d[k][i] for i in keys]
  remap={x:i for i,x in enumerate(keys)}
  for x,i in refs:x[i]=remap[x[i]]
 reorder('accessors',refs)
 reorder('bufferViews',[(x,'bufferView') for x in d['accessors']+d['images']])
 out=bytearray()
 for b in d['bufferViews']:
  start=b.get('byteOffset',0);b['byteOffset']=len(out)
  out.extend(data[start:start+b['byteLength']]);out.extend(bytes(-len(out)%4))
 d['buffers'][0]['byteLength']=len(out)
 j=json.dumps(d,separators=(',',':')).encode()
 j+=b' '*(-len(j)%4)
 file.write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(j)+len(out),len(j),b'JSON')+j+struct.pack('<I4s',len(out),b'BIN\0')+out)
