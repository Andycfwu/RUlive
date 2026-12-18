"""Original section plates sliced from the reopened building, no borrowed imagery."""
from check import *
from matplotlib import pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.ticker import MultipleLocator
from matplotlib.lines import Line2D
plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.spines.bottom':False,'axes.facecolor':'#f5f4ef','text.color':'#263440','axes.titleweight':'bold','axes.titlelocation':'left','axes.titlepad':10})
navy='#193b4b';red='#ab402e';teal='#007e7a';gold='#bb7919';grey='#b2b5ac';blue='#447baf'
walk=sh.from_wkb((R/'.work/walk.wkb').read_bytes())
def poly(ax,p,c,fill=False,width=1,alpha=1):
 for x in pieces(p):
  if fill:ax.fill(*x.exterior.xy,c,alpha=alpha)
  else:
   for path in [x.exterior,*x.interiors]:ax.plot(*path.xy,c=c,lw=width,alpha=alpha)
def base(ax,x0=427,x1=568,y0=331,y1=568):
 ax.set(xlim=(x0,x1),ylim=(y0,y1),aspect='equal')
 ax.ticklabel_format(style='plain',useOffset=False)
 ax.grid(alpha=.16);poly(ax,walk,grey,width=.5)
def label(ax,p,s,c=navy,**kw):
 ax.text(*p,s,c=c,fontsize=8,ha='center',va='center',bbox=dict(facecolor='white',alpha=.87,edgecolor='none',pad=1.2),**kw)
def legend_key(fig,data):
 fig.legend([Line2D([],[],color=c,lw=3) for c,s in data],[s for c,s in data],loc='lower center',ncol=len(data),frameon=False,bbox_to_anchor=(.5,.016))
def save(fig,name):
 fig.savefig(R/('previews/'+name+'.png'),dpi=155);plt.close(fig)
def head(fig,h,sub):
 fig.text(.05,.953,h,weight='bold',fontsize=17)
 fig.text(.05,.922,sub,fontsize=10)
fig,ax=plt.subplots(1,3,figsize=(15,9.6))
fig.subplots_adjust(left=.045,right=.98,bottom=.093,top=.85,wspace=.15)
head(fig,'4153    /    Evidence by level','North up     •     E − 155000, N − 187000 m     •     Historical A north and B south     •     Wall shading represents evidence, not circulation')
for a0,name in zip(ax,['01    Ground  /  visible groups','02    Lower upper tier  /  H42','03    Higher tier  /  H45.5']):
 base(a0);a0.set_title(name);poly(a0,ring,grey)
for k,p in zones.items():
 for j,cut in [(1,42),(2,45.5)]:
  if high[k]>cut:
   poly(ax[j],p,'#d4dedc',True);poly(ax[j],p,navy)
for j in [1,2]:
 for k in ['R06','R09']:
  if level[k]>[0,42,45.5][j]:poly(ax[j],extras[k][0],grey,True)
for p in cores.values():poly(ax[0],p,'#d6d2c7',True)
for r in rows(R/'bays.csv'):
 i=int(r['bay'][1:4]);start,end=float(r['start']),float(r['end'])
 color={'unknown':grey,'confirmed open':teal,'partially filled':red,'enclosed':gold}[r['visible_group_only']]
 ax[0].plot(*np.array([point(i,start),point(i,end)]).T,c=color,lw=3 if color!=grey else .8)
for j,i in [(1,103),(1,106),(1,105),(1,109),(1,20),(2,109),(2,20),(2,93),(2,100)]:
 ax[j].plot(*v[i:i+2].T,color=teal if i not in [93,100] else gold,lw=2.8)
for j in [0,1,2]:
 for x,y,name in [(451,551,'Towers'),(497,505,'A'),(523,430,'B'),(503,358,'Quads')]:label(ax[j],(x,y),name)
label(ax[0],(461,492),'Signed trial');label(ax[0],(480,467),'Two paths')
label(ax[1],(495,429),'F103');label(ax[1],(549,443),'Lower east')
label(ax[2],(532,381),'Link');label(ax[2],(526,437),'No second row')
legend_key(fig,[(teal,'Visible group · position provisional'),(red,'Partial ground infill'),(gold,'Weak registration'),(grey,'Unknown or roof only'),(navy,'Section envelope')])
save(fig,'Floors')
fig,axes=plt.subplots(1,2,figsize=(11,9))
fig.subplots_adjust(left=.056,right=.98,bottom=.09,top=.86,wspace=.17)
head(fig,'4153    /    Overhead registration','North up     •     Local E, N offsets in metres     •     Right panel shows the highest reopened surface against each patch sample')
for a0 in axes:base(a0)
ax,ax1=axes;ax.set_title('Mapped outline and exported roof boundary');ax1.set_title('Airborne cells  /  April 2023')
for k,p in zones.items():
 d=b[patch[k]+'_'+k];geo=sh.union_all(sh.polygons(d[:,:,:2]))
 poly(ax,geo,'#c8dad9',True);poly(ax,geo,navy,width=1.4)
for k,(p,par) in extras.items():poly(ax,p,'#79999d',True)
ax.plot(*ring.exterior.xy,c=red,ls='--',lw=1)
for i in [94,131]:
 ax.scatter(*v[i],s=35,c=red);label(ax,v[i]+[12,0],f'v{i}',red)
for k,x,y in [(1,515,421),(2,502,499),(3,469,524),(4,506,357),(5,552,470),(6,446,539),(7,532,440),(8,538,385),(9,450,529),(12,515,491)]:
 label(ax,(x,y),'R%02d'%k)
for a0 in axes:
 a0.axhline(452.375,ls=':',c=blue);a0.axvline(448.311,ls=':',c=blue)
data=rows(R/'roof-probes.csv')
x,y,z=np.array([[float(r['E'])-155000,float(r['N'])-187000,float(r['highest'])-float(r['observed'])] for r in data]).T
for c,sel in [(teal,abs(z)<=.20),(gold,abs(z)>.2),(red,np.isnan(z))]:ax1.scatter(x[sel],y[sel],s=.55,color=c)
poly(ax1,ring,navy,width=.35)
legend_key(fig,[(navy,'GLB'),(red,'Map dashes or missed cell'),(teal,'Within 20 cm'),(gold,'Beyond 20 cm'),(blue,'Tile cut')])
save(fig,'Overlay')
fig,ax=plt.subplots(1,2,figsize=(14,8.7));fig.subplots_adjust(left=.05,right=.98,bottom=.09,top=.84,wspace=.13)
head(fig,'4153    /    The two Tillett approaches','Target lines in rust are visibility probes     •     Each pier number is local to its labeled face     •     Green boundaries reserve views only')
for a0,bounds,ttl in zip(ax,[(456,534,446,534),(460,537,370,458)],['North circle  /  signed bay, elbow and panels','South circle  /  F103 and Quads link']):
 base(a0,*bounds);a0.set_title(ttl)
 for p in cores.values():poly(a0,p,'#dcd6cb',True)
 poly(a0,ring,navy)
 for key in ['Brick','Light','Side','Loop','Neck','Undercroft']:
  poly(a0,Polygon([[float(r['E'])-155000,float(r['N'])-187000] for r in rows(R/'reserve.csv') if r['study']==key]),teal)
 for r in rows(R/'sightlines.csv'):
  a0.plot([float(r['fromE'])-155000,float(r['edgeE'])-155000],[float(r['fromN'])-187000,float(r['edgeN'])-187000],c=red,lw=2)
 for r in rows(R/'contacts.csv'):
  p=[float(r['E'])-155000,float(r['N'])-187000]
  if not sh.box(bounds[0],bounds[2],bounds[1],bounds[3]).contains(Point(p)):continue
  if r['id'][0]=='P':
   a0.scatter(*p,s=13,c=navy,marker='s');a0.text(p[0]+.4,p[1]+.4,r['id'][-2:],fontsize=7)
  if r['feature']=='sill':a0.scatter(*p,s=14,c=gold)
for x,y,name in [(490,528,'Loop  F020'),(472,500,'F109'),(482,480,'Brick'),(487,464,'Light'),(526,488,'Rear hold'),(496,454,'F105'),(514,466,'F106'),(473,473,'Circle')]:label(ax[0],(x,y),name)
for x,y,name in [(483,413,'Circle'),(500,427,'F103'),(511,377,'F102'),(521,372,'F091')]:label(ax[1],(x,y),name)
legend_key(fig,[(grey,'Mapped walks'),(red,'View'),(teal,'Review zone'),(navy,'Foot or edge'),(gold,'Proposed sill')])
save(fig,'Controls')
# Slice the reopened triangle soup. Show only observations within a narrow corridor.
def section(ax,i,s,left,right,title,along=False):
 center=point(i,s,0) if not along else point(i,0,-2.32)
 vec=-basis(i)[1][1] if not along else basis(i)[1][0]
 norm=np.array([-vec[1],vec[0]])
 xy=t[:,:,:2]-center
 u=xy@vec;d0=xy@norm
 mask=(d0.min(1)<0)&(d0.max(1)>=0)&(u.min(1)<right)&(u.max(1)>left)
 lines=[];colors=[]
 for tri,n,dist in zip(t[mask],names[mask],d0[mask]):
  ends=[]
  for j in range(3):
   if (dist[j]<0)==(dist[j-1]<0):continue
   p=tri[j]+(tri[j-1]-tri[j])*dist[j]/(dist[j]-dist[j-1])
   ends.append([(p[:2]-center)@vec,p[2]])
  if len(ends)==2:
   lines.append(ends);colors.append(red if n in ['QuadsRecess','Classrooms','LowCanopy'] else gold if n.startswith('P') else navy)
 ax.add_collection(LineCollection(lines,colors=colors,lw=1.4))
 sel=abs((q[:,:2]-center)@norm)<.6
 for c,col in [(2,teal),(6,blue)]:
  pts=q[sel&(cl==c)]
  ax.scatter((pts[:,:2]-center)@vec,pts[:,2],color=col,s=6,alpha=.67)
 xs=np.arange(left,right,.2)
 ax.plot(xs,[grade(center+vec*x) for x in xs],c=teal,ls=':',lw=1.1)
 ax.set(xlim=(left,right),ylim=(35,53.25),ylabel='H  /  m',xlabel='Distance along cut  /  m')
 ax.set_title(title,fontsize=11);ax.grid(alpha=.2)
 ax.yaxis.set_major_locator(MultipleLocator(3))
 ax.axhline(39.79,c=grey,ls=':',lw=.8)
 cutrows.append([title,*(center+origin),*vec,left,right])
cutrows=[]
for page,settings in [('Sections',[(20,8.3,-5,23,'01   Loop to court    /    F020 at 8.30 m'),(109,5.4,-4,22,'02   Brick approach to return    /    F109 at 5.40 m'),(105,1.96,-7,19,'03   Light approach    /    F105 at 1.96 m'),(91,4.5,-9,14,'04   Across the neck    /    F091 at 4.50 m')]),('Wings',[(91,0,-16,30,'05   Longitudinal    /    B → neck → Quads',True),(103,34,-6,30,'06   South circle    /    west to east'),(130,9,-6,44,'07   Towers return    /    low grade and crown'),(106,14,-5,43,'08   Elbow    /    inside face toward east lawn')])]:
 fig,axes=plt.subplots(2,2,figsize=(13,9.5));fig.subplots_adjust(left=.065,right=.97,bottom=.13,top=.84,wspace=.22,hspace=.44)
 head(fig,'4153    /    '+('Passage sections' if page=='Sections' else 'Wing sections'),'Cuts from model.glb     •     EPSG 6526 and NAVD88 metres     •     Zero on the source edge or axis     •     H39.79 is a trial soffit     •     Independent horizontal scales')
 for a0,st in zip(axes.flat,settings):section(a0,*st)
 legend_key(fig,[(navy,'Export'),(gold,'Pier'),(red,'Door study'),(blue,'Building cells ±0.6 m'),(teal,'Ground cells and dotted interpolation')])
 save(fig,page)
table('cuts.csv','name E0 N0 dE dN from to',cutrows)
