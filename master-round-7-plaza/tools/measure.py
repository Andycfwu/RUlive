from core import *
from scipy.optimize import least_squares
p=lidar()
for name,a,i in glb(host,lambda n:n in ['Terrain / South Walkways','Paths / Student Center plazas','Terrain / South Lawns']):
 t=en(a['POSITION'])[i]
 print(name,a.keys())
 if 'Walk' in name:
  g=sh.polygons(t[:,:,:2]);b=sh.box(218,625,260,662);u=sh.union_all(g[sh.intersects(g,b)]).intersection(b)
  edge=sh.get_coordinates(u.simplify(.01));e=edge[(edge[:,0]<245.6)&(edge[:,0]>234)&(edge[:,1]>630.2)&(edge[:,1]<655)]
  print(e.round(2))
  print(least_squares(lambda q:np.linalg.norm(e-q[:2],axis=1)-q[2],[231,643,14],loss='soft_l1',f_scale=.05).x)
import matplotlib.pyplot as plt
fig,ax=plt.subplots(figsize=(10,9))
r=p[(p[:,0]>210)&(p[:,0]<260)&(p[:,1]>620)&(p[:,1]<667)&(p[:,2]<38)]
s=ax.scatter(*r[:,:2].T,c=r[:,2],s=3,vmin=34.65,vmax=36.8,cmap='turbo');fig.colorbar(s);ax.set_aspect('equal');ax.grid(alpha=.3)
fig.savefig('build/heights.png',bbox_inches='tight')
