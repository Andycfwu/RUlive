from readglb import *
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
import sys
draft='--block' in sys.argv
_,parts=decode(R/('.work/block.glb' if draft else 'model.glb'))
ink='#193348';teal='#087475';orange='#c55133';bg='#fafaf7';blue='#d6e7ed'
mpl.rcParams.update({'font.size':10,'text.color':ink,'axes.edgecolor':'#ccd4d7','axes.facecolor':bg,'figure.facecolor':bg,'xtick.color':ink,'ytick.color':ink,'axes.labelcolor':ink})
fig,ax=plt.subplots(figsize=(9,10),layout='constrained')
ax.set_title('4181    /    100 ROCK      •      UPPER ENVELOPE & BASES',loc='left',pad=17,weight='bold',fontsize=15)
def rect(a,b,c,d):return en([[a,c],[b,c],[b,d],[a,d]])
ax.fill(*ring.T,color=blue,label='Upper GIS footprint')
ax.fill(*rect(*ROAD).T,color='#f3dbce',label='Road test envelope')
for i,p in enumerate([[[0,MAIN],[K,MAIN],[K,64.8],[K-1.24,64.8],[K-1.24,L],[0,L]],[[END,0],[TIP,0],[TIP,D],[END,D]]]):
    ax.fill(*en(p).T,color=teal,label=None if i else 'Estimated ground blocks')
for i,(x,y,u,v) in enumerate(legs):
    ax.plot(*en([[x,y],[u,v]]).T,color=orange,lw=1.3)
    ax.annotate(f"S{i+1:02}",en([x,y]),xytext=(3,-9),textcoords="offset points",fontsize=7)
    ax.scatter(*en([x,y]),color=orange,s=18,label='Feet → heads' if not i else None,zorder=5)
for key,x,y,_,_,_,_ in doors:ax.scatter(*en([x,y]),s=26,marker='s',color='#ffca56',edgecolor=ink,zorder=5,label='Sills' if key=='Lobby_W' else None)
ax.plot(*np.vstack([ring,ring[0]]).T,lw=2.8,color=ink)
v=parts['Roof'].reshape(-1,3)
got=en([v[np.argmin(np.linalg.norm(v-[*p,ROOF],axis=1)),:2] for p in bounds])
ax.plot(*np.vstack([got,got[0]]).T,lw=1.35,ls='--',color='#45c8cc',label='GLB roof anchors')
for i,p in enumerate(ring):
    if i in [1,2,4,7]:ax.annotate(f'v{i}',p,xytext=[(3,4),(0,-13),(-15,5),(0,0),(-11,8),(0,0),(0,0),(4,5)][i],textcoords='offset points',weight='bold')
for x,y,txt,c in [(15,72,'MAIN','white'),(69,10,'SMALL','white'),(46,-15,'Roundabout',ink),(47,34,'Court',ink),(14,-5,'F001',ink),(58,25,'F007',ink)]:
    ax.text(*en([x,y]),txt,ha='center',va='center',color=c,weight='bold',rotation=-36.35)
ax.annotate('N',xy=(154978,187685),xytext=(154978,187673),ha='center',weight='bold',arrowprops=dict(arrowstyle='-|>',color=ink,lw=2))
ax.set(xlim=(154966,155092),ylim=(187533,187693),aspect='equal',xlabel='Easting  /  EPSG:6526   •   m',ylabel='Northing  /  m')
ax.ticklabel_format(useOffset=False,style='plain');ax.set_axisbelow(True);ax.grid(color='#dfe6e7')
ax.legend(loc='lower left',frameon=False,fontsize=9)
fig.savefig(R/'previews'/('Block-Plan.png' if draft else 'Plan.png'),dpi=180)
if draft:quit()
# A lengthwise cut through the proxy lane and a cross cut showing projected supports.
from matplotlib.patches import Rectangle
fig,axes=plt.subplots(2,1,figsize=(11,10),layout='constrained')
for ax,limits in zip(axes,[(-13,61),(-3,87)]):
    ax.set(xlim=limits,ylim=(33.5,70),aspect='equal',ylabel='H   /   NAVD88 m')
    ax.set_yticks([36,42,48,54.94,61.743,67.8]);ax.set_yticklabels(['36','42','48','54.94','61.743','67.8'])
    ax.grid(color='#e0e5e6');ax.set_axisbelow(True)
    ax.text(limits[1]-.7,68,'PROVISIONAL GRADE',ha='right',fontsize=9,color=orange,weight='bold')
def block(ax,a,b,h,H,color=blue):
    ax.add_patch(Rectangle((a,h),b-a,H-h,facecolor=color,edgecolor=ink,linewidth=1.25))
ax=axes[0]
ax.set_title('01     /     ALONG ROCKAFELLER      •      X = 46.25 m',pad=12,loc='left',weight='bold',fontsize=14)
block(ax,0,D,SOFFIT,ROOF)
ax.plot([0,0,D,D],[ROOF,RIM,RIM,ROOF],color=ink,lw=1)
ax.text(D/2,58.2,'Fifth floor',weight='bold',ha='center')
ax.text(0,63.1,'F001',ha='center');ax.text(D,63.1,'F007',ha='center')
ax.plot(np.arange(-13,62),[road(t) for t in range(-13,62)],ls='--',color=orange,lw=1.8)
for i,row in enumerate(rows(P/'crossing.csv')):
    if not 30<=float(row['along_from'])<45:continue
    t=(float(row['inward_from'])+float(row['inward_to']))/2
    if row['H2']:ax.scatter(t,float(row['H2']),color=teal,s=33,zorder=4)
    if row['H6'] and 5<=t<=19:ax.scatter(t,float(row['H6']),color=teal,s=33,zorder=4)
ax.axvspan(5,15,ymin=.07,ymax=.58,color='#f7ece4')
ax.annotate('',xy=(10,54.908),xytext=(10,36.12),arrowprops=dict(arrowstyle='<->',color=orange,lw=1.8))
ax.text(12,45.5,'18.788 m   /   conservative model gap\nH54.908 fixture to H36.120 proxy maximum',color=orange,va='center')
ax.text(15,38.6,'No class 2 returns in Y 5–15 m bins',ha='center',fontsize=9)
ax.text(35,59,'●   LiDAR cell medians by bin\n     F001 along 30–45 m',color=teal)
ax.set_xlabel('Y    /    roundabout (SW)     →     court (NE)     •     m')
ax=axes[1]
ax.set_title('02     /     ACROSS ROCKAFELLER      •      Y = 10 m',pad=12,loc='left',weight='bold',fontsize=14)
block(ax,0,W,SOFFIT,ROOF)
block(ax,END,TIP,36.06,NOTCH)
block(ax,END,W,NOTCH,SOFFIT)
for key,(lim,f,n) in roof_forms().items():
    a,b,c,d=lim
    if c<=10<=d:
        ax.fill([a,b,b,a],[ROOF,ROOF,f[0]*b+f[1]*10+f[2],f[0]*a+f[1]*10+f[2]],color=teal)
        ax.text((a+b)/2,64,key,ha='center',color='white',fontsize=9)
for i,(a,b,c,d) in enumerate(legs):
    ax.plot([a,c],[grade(a,b),SOFFIT],color=teal,lw=3,alpha=.72)
ax.text(39,58,'Continuous upper arm    /    83.52 m',ha='center',weight='bold')
ax.text(71,47,'Smaller base',ha='center',weight='bold')
ax.text(69,37.9,'Ground recess  →',fontsize=9,ha='center')
ax.text(14,64,'Inclined legs projected to this plane',color=teal,ha='center',fontsize=9)
ax.text(46.25,46,'11.5 m\ntest zone',ha='center',color=orange,weight='bold')
ax.add_patch(Rectangle((ROAD[0],road(10)),ROAD[1]-ROAD[0],54.8-road(10),facecolor='#f7ece4',edgecolor=orange,ls='--'))
ax.plot(np.arange(-2,87),[grade(x,10) for x in range(-2,87)],ls='--',color=orange,lw=1.6)
ax.text(16,34.1,'Main lobby behind cut at Y 45 m',fontsize=9,ha='center')
ax.set_xlabel('X    /    parking (NW)     →     Beck (SE)     •     m')
fig.savefig(R/'previews/Sections.png',dpi=180)

from elevations import panels
from matplotlib.patches import Patch
reg=list(panels())
table('facade.csv','face from_m to_m Hbase Htop courses from_top_rows_with_slot source confidence',
      [[side,round(a,3),round(b,3),z,h,n,' '.join(map(str,slots)),source,conf] for side,a,b,z,h,n,slots,source,conf in reg])
fig,axes=plt.subplots(2,1,figsize=(12,9))
fig.subplots_adjust(top=.87,hspace=.47,left=.073,right=.97,bottom=.135)
fig.text(.075,.945,'4181   /   Metal panels and visible breaks',fontsize=21,weight='bold')
fig.text(.075,.909,'Cues set the main stacks and dark runs. Fine joints and exact slot counts are estimates.',fontsize=11)
for ax,side in zip(axes,['SW','NW']):
    for loc,a,b,z,h,n,slots,source,conf in reg:
        if loc!=side:continue
        ax.add_patch(Rectangle((a,z),b-a,h-z,color='#badeda' if conf=='medium' else '#f3d9c4',ec=bg,lw=.8))
        for j in slots:
            y=h-(h-z)*j/n
            ax.fill_between([a+.014,b-.014],y-.163,y,color=ink,lw=.25)
    if side=='SW':
        ax.text(27,43,'Plaza and road below upper arm',ha='center')
        ax.text(13,63,'V04 + C401',ha='center',color=teal)
        ax.text(49,63,'C405 + P01',ha='center',color=teal)
        ax.text(72,63,'C416',ha='center',color=teal)
        ax.set_title('F001     /     Roundabout looking NE     ·     X from v2 toward Beck',loc='left',weight='bold')
        ax.set_xlim(-1,W+1)
    else:
        ax.text(20,43,'Open below overhang',ha='center')
        ax.text(12,63,'C401 + V04',ha='center',color=teal)
        ax.text(71,63,'V01    /    partial view',ha='center',color=orange)
        ax.text(72,33.7,'Service openings unresolved',ha='center',color=orange)
        ax.set_title('F002–003     /     Parking looking SE     ·     Y from v2 toward the north end',loc='left',weight='bold')
        ax.set_xlim(L+1,-1)
    ax.set_ylabel('NAVD88 H    /    m');ax.set_ylim(33,65)
    ax.set_axisbelow(True);ax.grid(color='#e5e7e6');ax.set_xlabel('Local station   /   m')
fig.legend(handles=[Patch(color='#badeda',label='Visible group, medium confidence'),Patch(color='#f3d9c4',label='Provisional run, low confidence'),Patch(color=ink,label='Slot in trial layout')],loc='lower center',ncol=3,frameon=False,bbox_to_anchor=(.5,.022))
fig.savefig(R/'previews/Elevations.png',dpi=160)
fig,(ax,bx)=plt.subplots(1,2,figsize=(12,5.4),gridspec_kw={'width_ratios':[1.4,1]})
fig.subplots_adjust(top=.78,left=.074,right=.98,bottom=.18,wspace=.27)
fig.text(.073,.91,'R02     /     A stepped profile beside the inclined roofs',fontsize=18,weight='bold')
fig.text(.073,.85,'USGS class 6    ·    278 cells    ·    245 on trim within 20 cm    ·    33 outside the estimated footprint',fontsize=10)
s=rows(R/'r02-cells.csv')
q=np.array([[float(row[k]) for k in ['X','Y','H']] for row in s])
colors=[orange if row['new_outlier']=='True' else teal for row in s]
ax.plot([24.17,27.28],[62.786]*2,'--',color='#969da1',label='Round 1 cap')
ax.plot(*np.array(trim_profile).T,color=ink,lw=2,label='Round 2 profile')
ax.scatter(q[:,0],q[:,2],c=colors,s=10,alpha=.66)
ax.set(xlabel='Across roof   /   X (m)',ylabel='NAVD88 H (m)',ylim=(62.28,63.25),xlim=(23,29.6))
ax.legend(loc='lower right',frameon=False)
bx.add_patch(Rectangle((24,47.4),2.57,50.45,color='#dceae9'))
for key,(lim,_,_) in roof_forms().items():
    a,b,c,d=lim
    if a>30:continue
    bx.add_patch(Rectangle((a,c),b-a,d-c,color=blue))
    bx.text(21.3,(c+d)/2,key,weight='bold')
bx.scatter(q[:,0],q[:,1],c=colors,s=10)
bx.set(xlabel='Plan    /    X (m)',ylabel='Y (m)',xlim=(21,30),ylim=(45,100))
for axis in [ax,bx]:axis.set_axisbelow(True);axis.grid(color='#e1e5e4')
fig.text(.074,.045,'Orange cells miss the revised trim. The unverified group beyond X 27 m is excluded.',color=orange)
fig.savefig(R/'previews/R02.png',dpi=165)
