"""Primitives in F019 station, outward and NAVD88 height. Local frame is left-handed."""
from frame import *
from collections import defaultdict
import math
out=defaultdict(list)
WALK='Site7 / Beck '
GROUP='Beck / '
def face(mat,*ps):
 q=np.asarray(ps,float)
 out[mat].append(q[:3])
 if len(q)==4:out[mat].append(q[[0,2,3]])
def block(m,x,X,y,Y,z,Z,top=True):
 assert X>x and Y>y and Z>z,(x,X,y,Y,z,Z)
 a,b,c,d=(x,y,z),(X,y,z),(X,Y,z),(x,Y,z)
 e,f,g,h=(x,y,Z),(X,y,Z),(X,Y,Z),(x,Y,Z)
 for pts in [(a,b,f,e),(b,c,g,f),(c,d,h,g),(d,a,e,h),(d,c,b,a)]:face(m,*pts)
 if top:face(m,e,f,g,h)
def rod(m,a,b,r=.021,n=12):
 a,b=np.array(a),np.array(b)
 v=(b-a)/np.linalg.norm(b-a)
 u=np.cross(v,[0,0,1] if abs(v[2])<.9 else [1,0,0]);u/=np.linalg.norm(u)
 circ(m,a,b,r,n,u,np.cross(v,u))
def circ(m,a,b,r,n,u,v):
 t=np.arange(n+1)*2*np.pi/n
 p=r*(np.outer(np.cos(t),u)+np.outer(np.sin(t),v))
 for s,e in zip(p,p[1:]):
  face(m,a+s,a+e,b+e,b+s)
  face(m,a,a+e,a+s);face(m,b,b+s,b+e)
def pipe(m,P,r=.021,bend=.079):
 # Continuous swept round pipe. Tangent arcs at changes of direction.
 P=np.array(P,float);vec=np.diff(P,axis=0);L=np.linalg.norm(vec,axis=1);vec/=L[:,None]
 path=[(P[0],vec[0])]
 for i,o in enumerate(P[1:-1]):
  a,b=vec[i:i+2];angle=np.arccos(np.clip(a@b,-1,1))
  if angle<.003:continue
  d=min(bend*np.tan(angle/2),L[i]*.46,L[i+1]*.46)
  p,q=o-d*a,o+d*b
  for t in np.linspace(0,1,8):
   w=(1-t)*a+t*b
   path.append(((1-t)**2*p+2*t*(1-t)*o+t*t*q,w/np.linalg.norm(w)))
 path.append((P[-1],vec[-1]))
 v=path[0][1];u=np.eye(3)[np.argmin(abs(v))]
 phi=np.linspace(0,2*np.pi,13)
 for j,(o,v) in enumerate(path):
  u=u-v*(u@v);u/=np.linalg.norm(u)
  p=o+r*(np.outer(np.cos(phi),u)+np.outer(np.sin(phi),np.cross(v,u)))
  for i in range(12):
   if j:face(m,prev[i],prev[i+1],p[i+1],p[i])
   else:face(m,o,p[i+1],p[i])
   if j==len(path)-1:face(m,o,p[i],p[i+1])
  prev=p
def emit(key,attrs):
 res={}
 for k,v in attrs.items():
  f=key.replace(' / ','-').replace(' ','_')+'-'+k+'.bin'
  assert np.isfinite(v).all()
  np.asarray(v,dtype='<u4' if k=='indices' else '<f4').tofile('build/'+f)
  res[k]=f
 return res
def export(mat,faces):
 p=np.array(faces)[:,::-1]
 t=gl(p)
 normal=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
 size=np.linalg.norm(normal,axis=1)
 assert min(size)>1e-10,(mat,min(size))
 normal/=size[:,None]
 pos=t.reshape(-1,3)
 attrs=dict(POSITION=pos,NORMAL=normal.repeat(3,axis=0),indices=np.arange(len(pos)))
 if mat in ('Brick','Stone','Concrete','Tread','Curb','Landing','Ramp','Top','Grass'):
  # Plan mapping on horizontal faces, upright coursing on returns.
  tn=np.c_[normal[:,2],np.zeros(len(t)), -normal[:,0]]
  tn[np.linalg.norm(tn,axis=1)<.4]=[1,0,0]
  tn-=normal*(tn*normal).sum(1)[:,None];tn/=np.linalg.norm(tn,axis=1)[:,None]
  bt=np.cross(normal,tn)
  # same 4 m texture repeat and fold as RUL_BECK
  uv=np.stack([(t*tn[:,None]).sum(2),-(t*bt[:,None]).sum(2)],axis=-1)
  if mat=='Brick':
   uv[:,:,1]-=35
   attrs['TANGENT']=np.c_[tn,-np.ones(len(tn))].repeat(3,axis=0)
  attrs['TEXCOORD_0']=uv.reshape(-1,2)/(4 if mat=='Brick' else 2.45)
  # Register the concrete finish to the actual wall edges in S,D, independent
  # of the triangulation or slope. All dimensions below are in local metres.
  if mat in ('Landing','Ramp','Tread'):
   origin,span={'Landing':((7.2,-.18),3.9),'Ramp':((8.6,2.32),10.),'Tread':((10.8,-.1),2.8)}[mat]
   attrs['TEXCOORD_0']=(p[:,:,:2].reshape(-1,2)-origin)/span
 return emit(mat,attrs)
