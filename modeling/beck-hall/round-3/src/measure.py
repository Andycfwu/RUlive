import numpy as np,json,struct
from pathlib import Path
def load(name):
 f=Path('../../../master-round-6/field-2026-12-17/originals')/(name+'.glb')
 r=f.read_bytes();n=int.from_bytes(r[12:16],'little'); d=json.loads(r[20:20+n])
 assert all(set(a).isdisjoint(['matrix','translation','rotation','scale']) for a in d['nodes'])
 def array(i):
  a=d['accessors'][i];b=d['bufferViews'][a['bufferView']]
  dt=np.dtype({5125:'<u4',5123:'<u2',5126:'<f4'}[a['componentType']]);k=3 if a['type']=='VEC3' else 1
  return np.ndarray((a['count'],k),dtype=dt,buffer=r,offset=28+n+b.get('byteOffset',0)+a.get('byteOffset',0),strides=(b.get('byteStride',dt.itemsize*k),dt.itemsize))
 pr=d['meshes'][0]['primitives'][0]
 p=array(pr['attributes']['POSITION']).astype(float)
 return p,array(pr['indices']).reshape(-1,3)
def rot(p,a):
 t=np.deg2rad(a);c,s=np.cos(t),np.sin(t)
 return p@np.array([[c,0,-s],[0,1,0],[s,0,c]])
def modes(p,step=.05,k=8):
 q,n=np.unique(np.round(p/step),return_counts=True);ix=np.argsort(-n)
 return ' '.join('%g:%d'%(q[i]*step,n[i]) for i in ix[:k])
def test(name):
 p,f=load(name);a,b,c=p[f].transpose(1,0,2);N=np.cross(b-a,c-a);w=np.linalg.norm(N,axis=1)
 theta=np.degrees(np.arctan2(N[:,2],N[:,0]));mask=abs(N[:,1])<w*.25
 print(name,len(p),len(f),modes(p[:,1]),np.histogram(theta[mask]%90,bins=90,range=(0,90),weights=w[mask])[0].argsort()[-5:])
 print('PCA',np.linalg.eigh(np.cov(p[:,[0,2]].T))[1])
if __name__=='__main__':
 import sys
 for arg in sys.argv[1:]:test(arg)
def scatter(p,path,w=1450,scale=28):
 from PIL import Image,ImageDraw
 # plan, elevation, upward undersides, end projection
 x,y,z=p.T; x=x-x.min()+1;z=z-z.min()+1; y=y-y.min()+1
 s=scale;k=round((z.max()+2)*s);h=round((y.max()+2)*s)
 im=Image.new('RGB',(w,k*2+h),'#162834');d=ImageDraw.Draw(im)
 for a,b in [(x,z),(x,-y+(k+h)/s),(x,z+(k+h)/s),(z,-y+(k+h)/s)]:
  if a is z:a=a+w/s-z.max()-1
  m=(y>y.max()*.57) if b.min()>(k+h)/s else (y>1.65)&(y<4.45) if b.max()<k/s else np.ones(len(a),bool)
  d.point(list(zip(a[m]*s,b[m]*s)),'#86ccd8')
 im.save(path)
