"""Measured-in-model route from the Rockafeller sidewalk to the Beck stair."""
from frame import *
from matplotlib.collections import PolyCollection
import matplotlib.pyplot as plt
fig,(ax,b)=plt.subplots(2,1,figsize=(11,8.45),gridspec_kw={'height_ratios':[3.7,1]},layout='constrained')
fg='#223a46';accent='#ba213c';sand='#faf8f2'
fig.patch.set_facecolor(sand)
ax.set_aspect('equal');ax.set_xlim(7,128);ax.set_ylim(9,83);ax.axis('off')
ax.set_title('100 Rock    /    Walks to Beck Hall',weight='bold',loc='left',color=fg,pad=12,fontsize=17)
ax.set_title('Livingston     •     4181   +   4145',loc='right',color=fg,pad=12,fontsize=11)
def paint(t,c,z):
 ax.add_collection(PolyCollection(t[:,:,:2],facecolors=c,edgecolors='none',zorder=z))
for n,m,t in read(base/'assets/Livingston.glb',lambda n:audit.terrain(n)):
 t=local(t)
 if not len(t):continue
 c='#d8dccc' if 'Lawn' in n or 'Turf' in n else '#929895' if 'Roadway' in n or 'Asphalt' in n else '#bcb793' if 'Beds' in n else '#c4bcad' if 'Pavers' in n else '#fffefd' if 'White' in n else '#d4ae8e' if 'Brick' in n else '#ece8dc'
 paint(t,c,1)
for n,m,t in read(base/'assets/Livingston.glb',lambda n:n.startswith(('RUL_BECK_','RUL_RBS_','Beck / Brick'))):
 t=t[(t[:,:,2].min(1)<38.9)&(t[:,:,2].max(1)>34.2)]
 paint(t,'#52656a',2)
for x,y,w,h in [(0,45.35,32.68,55.27),(59.35,0,20,20.19),(97.5,51.24,20.5,19.32),(117.9,60.4,10.2,5.47)]:
 ax.add_patch(plt.Rectangle((x,y),w,h,color='#52656a',zorder=2))
for row in csv.DictReader(open('assets/placements.csv')):
 if row['item']=='deciduous tree':
  x,y=map(float,[row['U'],row['V']])
  ax.add_patch(plt.Circle((x,y),1.12,facecolor='#7f9967',edgecolor='#688455',lw=.7,zorder=3))
def mark(x,y,label,c='white',size=9):
 ax.text(x,y,label,ha='center',va='center',fontsize=size,color=c,weight='bold',zorder=6)
def path(xy,c):
 ax.plot(*xy.T,color='white',lw=4,zorder=4)
 ax.plot(*xy.T,color=c,lw=2.3,zorder=5)
 ax.scatter(*xy[[0,-1]].T,s=36,facecolors=c,edgecolors='white',zorder=6)
rows=list(csv.DictReader(open('assets/routes.csv')))
sea='#17766c'
for k in ['West lobby','East lobby','Beck side SW','Beck side NE','To ramp','North walk','Crossing to Beck']:
 a=np.array([[r['distance_m'],r['E'],r['N'],r['H']] for r in rows if r['route']==k],float)
 path(sd(a[:,1:3]),accent if k=='Crossing to Beck' else sea)
mark(19.7,50,'RBS lobby');mark(69.4,15,'RBS doors');mark(112,59,'BECK HALL',size=10)
mark(93.5,72.8,'Upper walk',fg);mark(34.5,23.6,'Crossing',fg)
mark(74,43.6,'Beck walk',accent);mark(108,42,'Lower entrance via stairs or ramp',fg,8)
ax.annotate('',xy=(96.16,56.93),xytext=(103,43.7),arrowprops=dict(arrowstyle='->',color=fg),zorder=6)
ax.plot([111,121],[14,14],color=fg,lw=2);mark(116,16,'10 m',fg)
ax.annotate('',xy=(113,32),xytext=(117,26.56),arrowprops=dict(arrowstyle='-|>',lw=1.8,color=fg));mark(112.2,33.3,'N',fg)
b.set_facecolor(sand);b.spines[:].set_visible(False);b.grid(axis='y',color='#d4d3c9')
b.plot(a[:,0],a[:,3],color=accent,lw=2.5)
b.fill_between(a[:,0],a[:,3],35,color=accent,alpha=.08)
b.set_xlim(0,a[-1,0]);b.set_ylim(35,36.91);b.tick_params(length=0,colors=fg,pad=7)
b.set_title('Red route    /    Modeled elevation in metres, NAVD88',loc='left',color=fg,weight='bold',fontsize=11)
b.set_xlabel('Distance from the crossing toward Beck’s upper landing (m)',color=fg)
fig.savefig('previews/routes.png',dpi=155)
