from entries import *
import json,struct
from PIL import Image,ImageDraw
raw=open('../../../master-round-6/field-2026-12-17/originals/LSC 4.glb','rb').read()
n=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+n]);a=g['accessors'][0];view=g['bufferViews'][a['bufferView']]
u,Y,v=np.frombuffer(raw,'<f4',a['count']*3,28+n+view.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,3).T.astype(float)
def rot(t):
 c,s=np.cos(np.radians(t)),np.sin(np.radians(t));return c*u-s*v,s*u+c*v
m=(Y>.65)&(Y<2.7)
def score(t):
 return sum(np.sum(np.bincount(np.round((x[m]+30)*35).astype(int))**2) for x in rot(t))
t=max(np.arange(-45,45,.15),key=score)
def plot(x,y,m,name,x0=-16,y0=-16,r=32):
 z=np.histogram2d(y[m],x[m],range=[[y0,y0+r],[x0,x0+r]],bins=800)[0]
 im=Image.fromarray((np.clip(np.log1p(z)*76,0,255)).astype('uint8'))
 d=ImageDraw.Draw(im)
 for i in range(0,r,2):
  p=i*800/r;d.text((p,0),str(x0+i),255);d.text((0,p),str(y0+i),255);d.line((p,15,p,800),35);d.line((15,p,800,p),35)
 im.save('.work/'+name+'.png')
print(t,str(g['nodes'])[:300]);plot(*rot(t),m,'fit')
u0,v0,H,k=np.load('.work/H8D8.npy').T
X,D0=((np.c_[u0,v0]-S.a)@np.array([S.u,S.v]).T).T
plot(X,D0,(H>40)&(H<42.8),'return')
A,B=rot(t)
# Picked line intersections from density peaks in the orthogonalized (B,-A) plan.
src=np.array([[.64,-.29],[4.25,-.32],[11.07,4],[11.79,4],[-7,-.27]])
target=np.array([[-9.445,1.71],[-5.885,1.71],[1.1,6.2],[1.80,6.2],[-17.05,1.71]])
# Angle and translation from columns plus seat / wall plane constraints only.
def fit(k):
 c,s=np.cos(np.radians(k)),np.sin(np.radians(k))
 Q=np.array([[c,s],[-s,c]])
 diff=target-src@Q
 diff[2:4,1]=np.nan;diff[4,0]=np.nan
 delta=np.nanmean(diff,axis=0);err=delta-diff
 return np.nanmean(err**2)**.5,Q,delta,err
k=min(np.arange(-3,3.01,.01),key=lambda k:fit(k)[0])
rmse,Q,delta,err=fit(k)
print('B,-A plane rotation',k,'rotation matrix postmultiply',Q,'offset',delta,'rms normal residual',rmse)
print('picked B,-A, target x,d, residual x,d (nan unconstrained)\n',np.c_[src,target,err])
x,d=(np.c_[B,-A]@Q+delta).T
h=Y+37.405-1.00
print('local x,d,H min max',[(float(a.min()),float(a.max())) for a in (x,d,h)])
for name,b,a,ref in [('held tip',11.42,5.57,7.97),('held canopy',7.4,2.49,4.94),('held seat rear',-6.0,-.77,1.29)]:
 p=[b,a]@Q+delta;print(name,p,'depth delta',p[1]-ref)
print('rear flat and landing residual',3.11+36.405-(36.67+2.805),.27+36.405-36.67)
print('scale check',3.61/3.56,.72/.70)
print('strip n and ranges')
m=(X>2)&(X<13)&(D0>0)&(D0<3)&(H>41.5)&(H<41.78)
print(m.sum(),np.c_[X,D0,H][m].min(0),np.c_[X,D0,H][m].max(0))
plot(x,h-36,abs(d-1.5)<.5,'elevation',-16,-4,24)
plot(d,h-36,abs(x-1.45)<.45,'profile',-4,-3,14)
