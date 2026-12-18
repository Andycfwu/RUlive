from common import *
import matplotlib.pyplot as plt
import survey
fig,ax=plt.subplots(figsize=(14,11))
for k,g in roads:
 if g.intersects(sh.box(155240,187310,155600,187610)):
  print(k['Road_Name'],g.bounds)
  for r in sh.get_parts(g): ax.plot(*r.xy,'r',lw=1)
for g in sh.get_parts(walk):
 ax.fill(*g.exterior.xy,color='wheat')
 for i in g.interiors:ax.fill(*i.xy,color='white')
for k in [4146,4153,4147,4152,4176,4160]:
 g=polys[k]
 ax.fill(*g.exterior.xy,color='darkslategray',alpha=.7)
 print(k,g.centroid.xy, [round(g.distance(polys[j]),2) for j in [4147,4153]])
 for n,pt in enumerate(g.exterior.coords):
  if k in [4147,4153] and (n%5==0 or k==4147):ax.text(*pt,str(n),fontsize=8)
ax.set_aspect('equal');ax.set_xlim(155235,155610);ax.set_ylim(187310,187610)
ax.set_xticks(np.arange(155240,155610,20));ax.set_yticks(np.arange(187320,187610,20));ax.grid(alpha=.25)
ax.ticklabel_format(useOffset=False);fig.tight_layout();fig.savefig(here/'build/map.png',dpi=84)
