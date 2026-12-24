from pathlib import Path
import json,numpy as np,sys
D=Path(__file__).resolve().parent;M=D.parent; R=M/'master-round-11-5/out';W=M.parent/'RUlive-worktrees'
def read(p):return json.loads(p.read_bytes())
A={a['id']:Path(a['packet'])/'out' for a in read(M/'modeling/round-13/assignments.json')}
m=read(R/'manifest.json')
base={(a['id'][9:],a['lod']):R/a['path'] for a in m['assets'] if a['kind']=='building'}
new={(a['id'],v['lod']):p/v['path'] for k,p in A.items() if k not in ['QA','GEN'] for a in read(p/'index.json')['buildings'] for v in a.get('variants',[])}
def parse(b):
 n=int.from_bytes(b[12:16],'little');j=json.loads(b[20:20+n]);buf=b[28+n:]
 def get(i):
  a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];d=np.dtype({5126:'f',5123:'H',5125:'I',5121:'B'}[a['componentType']]);l={'SCALAR':1,'VEC3':3,'VEC4':4,'VEC2':2}[a['type']]
  return np.ndarray((a['count'],l),dtype=d,buffer=buf,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',d.itemsize*l),d.itemsize))
 return j,buf,get
if __name__=='__main__':
 for i in sys.argv[1:]:
  for source in [base,new]:
   j,buf,get=parse(source[i,1].read_bytes())
   print(i,len(j['nodes']),len(j['meshes']),str([(p.get('material'),j['accessors'][p['attributes']['POSITION']]['count'],list(p['attributes'])) for mesh in j['meshes'] for p in mesh['primitives']])[:240])
   print([m.get('name') for m in j.get('materials',[])][:16])
   if i=='3749':
    for p in j['meshes'][0]['primitives']:
     a=get(p['attributes']['POSITION']);print(a.min(0),len(a[a[:,1]<-4.201]),a[a[:,1]<-4.201][:3])
def triangles(blob):
 j,_,get=parse(blob)
 for mesh in j['meshes']:
  for p in mesh['primitives']:
   a=get(p['attributes']['POSITION']).astype(float)
   t=get(p['indices']).reshape(-1,3) if 'indices'in p else np.arange(len(a)).reshape(-1,3)
   yield a[t],p,get
def walls(i):
 import collections
 groups=collections.defaultdict(list)
 for t,p,get in triangles(base[i,1].read_bytes()):
  for tri,uv in zip(t,get(p['attributes']['TEXCOORD_0'])[get(p['indices']).reshape(-1,3)]):
   ends=np.unique(tri[:,[0,2]],axis=0)
   if len(ends)!=2:continue
   key=tuple(ends.flatten());groups[key].append((tri,uv))
 for k,v in groups.items():
  a,b=np.array(k).reshape(2,2);u=b-a;w=np.linalg.norm(u);u/=w;n=u[[1,0]]*[1,-1]
  tri=v[0][0]
  if np.cross(tri[1]-tri[0],tri[2]-tri[0])[[0,2]]@n<0:n=-n
  yield a,b,n,w,v
