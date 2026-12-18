from core import *
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.ticker import MultipleLocator
p=lidar();print(np.unique(p[:,3]),p.min(0),p.max(0))
fig,ax=plt.subplots(figsize=(14,13))
for n,a,i in glb(host,lambda n: terrain(n) or n.startswith(('Trees /','Furniture /'))):
 v=en(a['POSITION'])[i];t=v[:,:,:2]
 k=(t.min(1)<[380,880]).all(1)&(t.max(1)>[70,515]).all(1)
 if not k.any():continue
 col='#b4c790' if 'awn' in n or 'grass' in n else '#656b75' if any(j in n for j in ('Road','Pavement','Asphalt','Parking','apron')) else '#cb8e67' if any(j in n for j in ('Brick','Piazza','plaza','Paving')) else '#444' if 'Furniture' in n else '#506947' if 'Trees' in n else '#e9e4d6'
 if 'Crowns' in n:continue
 ax.add_collection(PolyCollection(t[k],color=col,linewidth=0,antialiased=False))
 if n.endswith(('Walkways','plazas','South Lawns','Disc lights','Southern stems','Trunks')):print(n,len(t[k]),v[k].min((0,1)),v[k].max((0,1)))
for l,b,r,h,name,step in [(100,520,360,870,'map',10),(170,570,315,706,'south',5),(110,735,240,865,'north',5)]:
 ax.set(xlim=(l,r),ylim=(b,h),aspect='equal');ax.xaxis.set_major_locator(MultipleLocator(step));ax.yaxis.set_major_locator(MultipleLocator(step));ax.grid(alpha=.3)
 fig.savefig('build/'+name+'.png',bbox_inches='tight',dpi=104)
plt.close()
