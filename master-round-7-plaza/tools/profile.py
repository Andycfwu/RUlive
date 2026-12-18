from core import *
from scipy.optimize import least_squares
p=np.load('build/cloud.npy');o=[232,641];p=p[np.linalg.norm(p[:,:2]-o,axis=1)<25]
def polar(o):
 x,y=(p[:,:2]-o).T
 return np.hypot(x,y),np.degrees(np.arctan2(y,x))
r,t=polar(o);z=p[:,2]
pts=[]
for a in range(-85,56,3):
 m=(t>a)&(t<a+3)&(r>11)&(r<15)&(abs(z-36.51)<.055)
 if m.any():pts.append(p[m,:2][r[m].argmax()])
v=np.array(pts)
fit=least_squares(lambda q:np.linalg.norm(v-q[:2],axis=1)-q[2],[232,642,14],loss='soft_l1',f_scale=.08).x
print(fit)
r,t=polar(fit[:2]);r-=fit[2]
for a in range(-85,70,10):
 m=(t>a)&(t<a+10)
 print(a,' '.join([str(round(np.median(z[h]),2)) if (h:=(m&(r>b)&(r<b+.2))).any() else '-' for b in np.arange(-.8,2.31,.2)]))
