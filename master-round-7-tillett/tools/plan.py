from frame import *
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
def plan(fn,dst):
 fig,ax=plt.subplots(figsize=(13,10));ax.set_aspect('equal')
 for n,m,t in read(fn,lambda n:old(n) or n.startswith(('Site7 / Tillett ','Tillett / '))):
  t=local(t)
  color='#ddeaad' if 'Lawn' in n else '#b9b8b2' if 'Walk' in n else '#b97c62' if 'Brick' in n else '#725338' if 'Bed' in n else '#1e5932' if 'Planting' in n else '#f2eddf'
  ax.add_collection(PolyCollection(t[:,:,:2],facecolors=color,edgecolors='none'))
 for n,m,t in read(T/'model.glb'):
  t=t[(t[:,:,2].min(1)<38)&(t[:,:,2].max(1)>38)]
  ax.add_collection(PolyCollection(t[:,:,:2],facecolors='#463735',edgecolors='#463735',linewidth=.42))
 ax.set_xticks(np.arange(-18,39,2));ax.set_yticks(np.arange(-26,22,2));ax.set_xlim(-16,36);ax.set_ylim(-25,19)
 ax.grid(alpha=.3);fig.tight_layout();fig.savefig(dst)
if __name__=='__main__':plan(source,'build/old.png')
