from common import *
import matplotlib.pyplot as plt
fig,ax=plt.subplots(figsize=(16,9))
for k,g in roads:
 if g.intersects(sh.box(154945,187365,155525,187710)):
  print(k['Road_Name'],g.bounds)
  for r in sh.get_parts(g): ax.plot(*r.xy,'r',lw=2)
for zones,col in [(walk,'#eee2b6'),(park,'#b2baba')]:
 for r in sh.get_parts(zones):
  ax.fill(*r.exterior.xy,color=col)
  for ring in r.interiors:ax.fill(*ring.xy,color='white')
for k in names:
 ax.fill(*polys[k].exterior.xy,color='#223c4a',alpha=.6)
for k in [4147,4152,4153,4160]:
 ax.fill(*polys[k].exterior.xy,color='gray',alpha=.4)
for r in data(4181,'supports'):ax.scatter(float(r['foot_E']),float(r['foot_N']),c='k',s=6)
for r in data(4181,'road'):ax.plot([float(r[q+'_E']) for q in ['low','high']],[float(r[q+'_N']) for q in ['low','high']],c='blue')
ax.set_aspect('equal');ax.set_xlim(154940,155530);ax.set_ylim(187350,187705);ax.plot([155070,155070,155510,155510],[187700,187576,187576,187700],c='k')
ax.ticklabel_format(useOffset=False);fig.tight_layout();fig.savefig(here/'build/map.png',dpi=86)
