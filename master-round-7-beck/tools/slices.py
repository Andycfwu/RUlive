from frame import *
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
p,ix=scan(); x,y,h=p.T
a=lidar()
fig,(l,r)=plt.subplots(1,2,figsize=(14,10))
for ax in [l,r]:
 ax.set_aspect('equal')
 ax.set_xticks(np.arange(6,21,.5));ax.set_yticks(np.arange(0,13,.5));ax.tick_params(labelsize=8,axis='x',rotation=90)
 ax.set_xlim(6,16);ax.set_ylim(13,-.5);ax.grid(alpha=.28)
q=p[(h>34.27)&(h<38.5)]
l.scatter(*q[:,:2].T,c=q[:,2],s=.14,vmin=34,vmax=38,cmap='turbo')
for n,m,t in read(mask=lambda n:n.startswith('Terrain / South')):
 if m in ('Lawn','WalkSouth'):r.add_collection(PolyCollection(t[:,:,:2],facecolors='#e5efd9' if m=='Lawn' else '#dfdcd5',edgecolors='none'))
q=a[(a[:,2]<38.6)&(a[:,2]>33.5)]
r.scatter(*q[:,:2].T,c=q[:,2],s=6,vmin=34,vmax=38,cmap='turbo')
fig.tight_layout();fig.savefig('build/plan.png',dpi=129)
fig,axs=plt.subplots(4,1,figsize=(15,11))
for i,(L,R) in enumerate([(0,2.3),(2.3,4.2),(4.2,8.3),(8.3,12.3)]):
 ax=axs[i];q=p[(y>L)&(y<R)]
 ax.scatter(q[:,0],q[:,2],s=.1,c=q[:,1],cmap='rainbow')
 ax.set_xlim(6.5,17 if i<2 else 14);ax.set_ylim(33.95,38.8)
 ax.set_xticks(np.arange(6.5,17 if i<2 else 14,.25));ax.tick_params(labelsize=7);ax.grid(alpha=.3)
fig.tight_layout();fig.savefig('build/cross.png',dpi=110)
