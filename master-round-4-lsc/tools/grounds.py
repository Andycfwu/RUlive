import numpy as np, shapely as sh, json, csv, struct
from pathlib import Path
src=Path('../modeling/student-center/round-4')
prev=Path('../master-round-4/assets/RuLive-Master.glb')
def table(name):return list(csv.DictReader((src/(name+'.csv')).open()))
center=np.array([155354.54178576-155235,187849-187687.59989071])
M=np.array([[-.80618001,-.59167034],[.59167034,-.80618001]])
origin=center+1.35*M[0]
def local(p):
 xz=(p[...,[0,2]]-origin)@M.T
 return np.concatenate([xz,p[...,1:2]+35],axis=-1)
def world(p):
 xz=p[...,:2]@M+origin
 return np.concatenate([xz,p[...,2:3]-35],axis=-1)[...,[0,2,1]]
paths='Paths / Student Center plazas'
grass='Terrain / South Lawns'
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
  assert not set(node)&{'matrix','scale','rotation','translation'}
  for p in d['meshes'][node['mesh']]['primitives']:
   yield name,{k:arr(v).astype(float) for k,v in p['attributes'].items()},arr(p['indices']).reshape(-1,3)
if __name__=='__main__':
 for name,attrs,idx in glb(prev,lambda n:n in [paths,grass]):
  p=attrs['POSITION'];t=local(p)[idx];cut=sh.box(-20,-3,4,11)
  tri=sh.polygons(t[:,:,:2])
  patch=sh.intersection(sh.union_all(tri[sh.intersects(tri,cut)]),cut)
  print(name,len(idx),patch.area,patch.simplify(.03).wkt[:1500])
  if 'TEXCOORD_0' in attrs:
   q=np.c_[p[:,0],p[:,2],np.ones(len(p))];coef=np.linalg.lstsq(q,attrs['TEXCOORD_0'],rcond=None)[0];print(coef,np.abs(q@coef-attrs['TEXCOORD_0']).max())
  sel=t[sh.intersects(tri,cut)]
  print('dets',np.percentile(np.linalg.det(sel[:,:2,:2]-sel[:,2:,:2]),[0,50,100]))
