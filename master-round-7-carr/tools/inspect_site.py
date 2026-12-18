from frame import *
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
fig,ax=plt.subplots(figsize=(16,9));ax.set_aspect('equal')
plt.yticks(np.arange(-26,19));plt.xticks(np.arange(-8,53,1))
ax.set_ylim(18,-15);ax.set_xlim(-8,53)
for n,m,t in read(mask=lambda n:n.startswith(('Site7 /','Terrain','Paths','Trees /','Streets','Commons','RUL_CARR_F006'))):
 t=t[((t.max(1)>[-8,-26,32])&(t.min(1)<[52,18,42])).all(1)]
 if not len(t) or 'Datum' in n:continue
 if n.startswith('RUL_CARR') and not any(q in n for q in ['Piers','Flags','Bank']):continue
 if 'Crown' in n:continue
 cl='#d88449' if 'Brick' in n or 'Brick' in m else '#b8d681' if 'awn' in m else '#5f3248' if 'Trunk' in n or 'Pier' in n or 'Bank' in n else '#31639b' if 'Flags' in n else '#535353' if 'Asphalt' in m else '#a45d18' if 'Mulch' in n else '#057833' if 'Plant' in n else '#aaa9af'
 ax.add_collection(PolyCollection(t[:,:,:2],facecolors=cl,edgecolors='none',zorder=5 if cl in ['#5f3248','#057833'] else 1))
ax.grid(alpha=.4,zorder=6);fig.tight_layout();fig.savefig('build/map.png')
fig,axs=plt.subplots(2,1,figsize=(18,8))
for j,arr in enumerate([scan()[0],lidar()]):
 ax=axs[j];ax.set_aspect('equal')
 ax.set_xticks(np.arange(-3,47));ax.set_yticks(np.arange(-12,8));ax.set_ylim(4,-10);ax.set_xlim(-3,46)
 x,y,z=arr[:,:3].T
 m=(z>35.75)&(z<38.26)
 ax.scatter(x[m],y[m],s=.8 if j==0 else 2,c=z[m],cmap='turbo')
 ax.grid(alpha=.4)
fig.tight_layout();fig.savefig('build/pts.png')
