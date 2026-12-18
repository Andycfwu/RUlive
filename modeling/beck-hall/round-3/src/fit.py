from lower import *
from measure import load,rot,modes
from scipy.spatial import cKDTree
from scipy.optimize import minimize
L=rot(load('Beck NE')[0],32.55)
# solid toe, steps, retaining walls and first straight, no glass
valid=(s>7.5)&(s<14.5)&(d>.1)&(d<11.5)&(h<37.9)&(h>33.8)
fit=valid&(d<6.2)
tree=cKDTree(L)
q=p[:,:3][:,[0,2,1]]
def dist(v,m):return tree.query(q[m]-v)[0]
v0=minimize(lambda a:np.mean(np.minimum(dist(a,fit),.18)**2),[12.8,34.12,3.74],method='Powell').x
print('S,H,D translation',v0)
for m in [fit,valid&~fit,valid&(d>2.8)&(h<35.15),valid&(d<2)&(s>10.8)&(s<13.4)&(h<35.5)]:
 print('nearest local surface',m.sum(),np.percentile(dist(v0,m),[25,50,75,90]))
x,y,z=L.T
for a in [-4.8,-4,-3,-2,0,4,6]:
 m=(abs(x-a)<.35)&(z<-3.5)
 print(a,modes(z[m&(y>2.6)],.01,2),modes(z[m&(y<1.9)],.01,2))
A=rot(load('Beck')[0],61)
x,y,z=A.T
for a in np.arange(-3.5,6,.5):
 m=(abs(x-a)<.25)&(y>.75)&(y<2.3)&(z<-6)
 print(a,modes(z[m],.05,2))
print('cross members',modes(x[(y>2.87)&(y<2.97)&(z>-5.96)&(z<-5.6)],.04,30))
# Frontage gauge independent of fascia height. Two wall planes and front lip.
for name,m,c,goal in [('left return',(abs(x+3.43)<.16)&(z>-5.2)&(z<-3)&(y>1),x+3.455,0),
 ('right return',(abs(x-5.9)<.16)&(z>-5.2)&(z<-1)&(y>1),x+3.455,9.372),
 ('lip',(abs(z+5.3)<.12)&(x>-3)&(x<5)&(y>3.4),z+6.885,1.585),
 ('low ribs',(abs(y-2.92)<.08)&(z<-5.5)&(z>-6.7),y+37.565,40.484),
 ('cups',(abs(y-3.28)<.08)&(z<-5.5)&(z>-6.7),y+37.565,40.855)]:
 print(name,m.sum(),np.percentile(c[m]-goal,[10,50,90]).round(4))
