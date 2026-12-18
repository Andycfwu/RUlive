from frame import *
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
def project(p,q):
 x,y,z,u,v,w,f=p;R=Rotation.from_rotvec([u,v,w]).as_matrix()
 a,b,c=(R@((np.array(q)-p[:3]).T))
 return np.array([340.5+f*a/(-b),454-f*c/(-b)]).T
q=np.array([[1.34,.30,35.66,78,621],[13.70,.30,35.65,635,622],[1.34,-.43,40.15,88,420],[13.70,-.43,40.15,627,420],[1.34,.30,44.2,94,243],[13.70,.30,44.2,619,243],[8.13,-7.0,35.67,418,605],[12.24,-7.0,35.67,543,605],[8.13,-7.,37.98,418,535],[12.24,-7.,37.98,543,535],[.1,.09,45.58,43,171],[1.0,-7,35.65,180,605]])
def residual(p):return (project(p,q[:,:3])-q[:,3:]).flatten()
p=np.r_[least_squares(lambda u:residual(np.r_[u,630]),[7.2,16,37.3,.19,0,0],loss='soft_l1',f_scale=4).x,630]
def at(i,j,h):
 ray=Rotation.from_rotvec(p[3:6]).as_matrix().T@np.array([(i-340.5)/p[-1],-1,(454-j)/p[-1]])
 return p[:3]+ray*(h-p[2])/ray[2]
if __name__=='__main__':
 print(p,residual(p).round(1))
 for label,i,j,h in [('bronze',114,662,35.55),('disc',48,662,35.55),('pole',123,640,35.55),('bench L',172,617,35.66),('bench R',270,617,35.66),('locker',610,628,35.65),('red',375,604,35.65),('blue',345,605,35.65),('bed',358,628,35.56),('bench L2',166,605,35.65),('curb',245,681,35.51)]:
  print(label,at(i,j,h).round(3))
 print('plate local origin',sd(data.grid([data.W,data.L])),data.W,data.L)
