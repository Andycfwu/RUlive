from core import *
from surface_read import load
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.ticker import MultipleLocator
fig,ax=plt.subplots(figsize=(11,11))
for n,m,t in load(host,lambda n:n.startswith(('Trees / Trunks','Furniture','Shelter','Terrain / Planting','Paths / Walks','RUL_A','Paths / A'))):
 w=t[:,:,:2];k=(w.min(1)<[-65,-40]).all(1)&(w.max(1)>[-125,-165]).all(1)
 if not k.any():continue
 if n.startswith('Furniture') or n.startswith('Shelter'):print(n,m,t[k].min((0,1)).round(2),t[k].max((0,1)).round(2))
 col='#b4c790' if n.startswith('Terrain') else '#a6a4a6' if n.startswith('RUL') else '#eee7dc' if n.startswith('Paths') else '#000' if 'Disc' in n else 'red' if 'cafe' in n else 'tan' if 'seat' in n else '#316633' if 'grass' in n else 'blue'
 ax.add_collection(PolyCollection(w[k],color=col,linewidth=0,antialiased=False,zorder=1 if n.startswith(('Terrain','Paths')) else 2 if n.startswith('RUL') else 3))
ax.set(xlim=(-120,-70),ylim=(-150,-80),aspect='equal');ax.xaxis.set_major_locator(MultipleLocator(5));ax.yaxis.set_major_locator(MultipleLocator(5));ax.grid(alpha=.4,zorder=5)
fig.savefig('build/N.jpg',bbox_inches='tight')
