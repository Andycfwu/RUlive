"""Measured-on-model routes and courtyard section, in the campus street frame."""
from frame import *
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.patches import Rectangle
from collections import defaultdict
paths=defaultdict(list)
for r in csv.DictReader(open('assets/routes.csv')):
 paths[r['route']].append([float(r[k]) for k in ('station','U','V','height')])
paths={n:np.array(a) for n,a in paths.items()}
navy='#21353d';muted='#4e6265';teal='#00706e';red='#b12939';gold='#c97618'
fig=plt.figure(figsize=(16,11.4),facecolor='#fcfbf7')
ax=fig.add_axes([.035,.057,.93,.847]);ax.set_aspect('equal');ax.axis('off')
ax.set_xlim(-145,200);ax.set_ylim(-148,76)
def box(x,y,w,h,col,z=0):
 ax.add_patch(Rectangle((x,y),w,h,fc=col,ec='none',zorder=z))
def text(x,y,s,size=11,color=navy,ha='left',weight='normal',**kw):
 ax.text(x,y,s,fontsize=size,color=color,ha=ha,va='center',weight=weight,zorder=14,**kw)
box(-145,-148,345,224,'#eeeae1')
test=lambda n:n.startswith(('RUL_A_','RUL_B_','RUL_C_','Terrain /','Paths /','Streets /','Site7 / ABC','Bridge / Garden deck'))
for n,m,t in read(base/'assets/Livingston.glb',test):
 t=t[((t.min(1)<[200,76,77])&(t.max(1)>[-145,-148,30])).all(1)]
 z=2
 if n.startswith('RUL_'):
  t=t[t[:,:,2].min(1)>42];color='#45575e';z=5
 elif 'Lawn' in n or n.endswith(('lawns','grass')):color='#d4e1c7'
 elif n.endswith(('Beds','Borders')):color='#a4bb9a';z=4
 elif n.startswith('Streets /') or n.endswith('aprons'):color='#d5d6d1';z=3
 elif n.startswith('Bridge /'):color='#b39067';z=6
 elif n.startswith(('Paths /','Site7 /')):color='#f8f6ef';z=4
 else:continue
 if len(t):ax.add_collection(PolyCollection(t[:,:,:2],facecolor=color,edgecolor=color,linewidth=.15,antialiased=False,zorder=z))
for k,t in paths.items():
 color=teal if 'parking' in k or 'rear walk' in k else red if 'garden' not in k.lower() and 'front' not in k.lower() else gold
 for w,c0 in [(5,'white'),(2.8,color)]:
  ax.plot(t[:,1],t[:,2],c=c0,lw=w,solid_capstyle='round',zorder=7 if w==5 else 8)
for x,y in [(-19.3,39.2),(-17.9,54.65),(155.45,39.35),(155.32,54.8),(-84,-5.02)]:
 ax.plot(x,y,'o',ms=7,mfc='white',mec=navy,mew=1.6,zorder=10)
for x,y,s in [(-122,-36,'A'),(4,47,'B'),(134,47,'C')]:
 text(x,y,s,18,'white','center','bold')
for x,y,s in [(-65.4,16,'Crossing'),(-97,-18,'Qdoba'),(-99,-54,'HOJA'),(-93,-104,'Diner'),(68,45,'Garden'),(80.5,68,'Parking walk'),(7,19,'B court'),(132,19,'C court'),(68,-22,'Joyce Kilmer Avenue')]:
 text(x,y,s,10,navy,'center','bold',bbox=dict(boxstyle='round,pad=.28',fc='#fcfbf7',ec='none',alpha=.93))
box(-71,-148,272,116,'#fcfbf7',9)
ax.annotate('',(-133,62),(-124,50),arrowprops=dict(arrowstyle='-|>',mutation_scale=16,color=navy,lw=1.6),zorder=15)
text(-136,65,'N',11,navy,'center','bold')
ax.plot([-111,-86],[61,61],c=navy,lw=2,zorder=10)
text(-98.5,66,'25 m',10,navy,'center')
fig.text(.035,.945,'Livingston Apartments',fontsize=26,weight='bold',color=navy)
fig.text(.965,.947,'RUlive    /    ROUND 7     •     WALKING ROUTES',fontsize=12,weight='bold',color=muted,ha='right')
for x,c0,s in [(-66,red,'Shops and courtyards'),(10,teal,'Parking connections'),(84,gold,'Street and garden')]:
 ax.plot([x,x+9],[-43,-43],lw=3,c=c0,zorder=11)
 text(x+12,-43,s,11)
ax.plot(155,-43,'o',ms=7,mfc='white',mec=navy,mew=1.6,zorder=11)
text(159,-43,'Entry pair',11)
text(-66,-58,'Between the courtyard paths',16,navy,weight='bold')
t=paths['B courtyard to C courtyard'];d,h=t[:,0],t[:,3]
text(196,-58,f'{d[-1]:.1f} m along path     /     {h[-1]-h[0]:+.2f} m net rise',12,muted,'right')
chart=fig.add_axes([.27,.179,.665,.174],facecolor='#fcfbf7')
chart.fill_between(d,34.6,h,fc='#f6e5e4');chart.plot(d,h,lw=2.5,c=red)
chart.set_xlim(0,d[-1]);chart.set_ylim(34.6,37.8);chart.spines[:].set_visible(False)
chart.set_xticks(np.arange(0,175,25));chart.set_yticks([35,36,37],['35 m','36 m','37 m'])
chart.tick_params(axis='both',length=0,pad=6,colors=muted,labelsize=10)
chart.grid(axis='y',color='#d7d7d4',lw=.6);chart.set_axisbelow(True)
for p,s in [(3,'B'),(65,'Green passage'),(88,'Garden'),(111,'Green passage'),(171,'C')]:
 y0=h[abs(d-p).argmin()]
 chart.plot(p,y0,'o',ms=5,c=red)
 chart.text(p,y0+(.2 if p not in (65,111) else -.38),s,ha='center',size=10,color=navy,weight='bold')
text(-66,-134,'Heights in metres above NAVD88, sampled on the model. Vertical scale exaggerated.',11,muted)
text(-66,-141,'Lines show tested paths. The diagonal timber deck was checked separately in Walk mode.',11,muted)
fig.savefig('previews/routes.png',dpi=150)
