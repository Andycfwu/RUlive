"""Test all point classes and same-pulse returns before inferring a recess."""
from measure import *
from collections import Counter
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
def outline(mesh):
    walls = real(mesh[prefix + "GroundReserve"])
    edges = []
    for t in walls:
        q = t[t[:, 2] < 35, :2]
        if len(q) == 2:
            edges.append(sh.LineString(q))
    polys = list(sh.get_parts(sh.polygonize(edges)))
    assert len(polys) == 1
    return polys[0]

a=np.load('.work/all.npy')
xy=a[:,:2];uv=local(xy)
ring=sh.Polygon(V)
current=outline(m)
base=outline(prior)
assert (base^outline(prior)).area==0
pocket=outline({prefix+'GroundReserve':load(Path('../round-2/studies/Pocket.glb'))[1]['Study_GroundReserve']})
inside=sh.contains_xy(ring,*xy.T)
assert (sum(inside&(a[:,3]==2)),sum(inside&(a[:,3]==6)))==(417,34704)
conflict=sh.contains_xy(base,*xy.T)&(a[:,3]==2)
deep=conflict&~sh.contains_xy(pocket,*xy.T)
assert (sum(conflict),sum(deep))==(56,49)
ix=np.flatnonzero(deep)
dep=sh.distance(ring.boundary,sh.points(xy[ix]))
idx=ix[dep.argmax()]
def cover(name):
 t=real(m[prefix+name])[:,:,:2]
 return sh.union_all(sh.polygons(t)[abs(np.linalg.det(t[:,:2]-t[:,2:]))>1e-7])
r11=cover('R11');r22=cover('R22')
def classify(pt):
 for name,poly in [('R11',r11),('R22',r22)]:
  if poly.contains(sh.Point(pt)):return name
 return 'beside'
paired=[];table=[]
for k,d in zip(ix,dep):
 b=a[(a[:,9]==a[k,9])&(a[:,4]==a[k,4])]
 assert len(b)==int(a[k,8]) and len(set(b[:,7]))==len(b)
 top=b[b[:,7].argmin()]
 multi=len(b)>1
 if multi:paired.append([k,top])
 table.append([k,*xy[k],a[k,2],d,classify(xy[k]),int(a[k,4]),'%.9f'%a[k,9],int(a[k,7]),len(b),int(top[3]),top[2],np.linalg.norm(top[:2]-xy[k]),heights(fit,xy[k])[0][0]])
save('recess-pulses.csv','point E N H depth_m above sourceID gps_time return_n total first_class first_H horizontal_delta fit_H',table)
print('deep',idx,xy[idx],uv[idx],dep.max(),a[idx,2],Counter(r[5] for r in table),Counter((r[9],r[10]) for r in table))
print('multi',len(paired),np.percentile([r[-3] for r in table if r[9]>1],[0,50,100]),max(r[-2] for r in table))
with open('recess-pulses.csv') as f:print(next(r for r in csv.DictReader(f) if int(r['point'])==idx))
# Raw samples are distinguished from mesh data and interpolation.
ink='#163447';orange='#be5022';blue='#4264a1';teal='#007169';grey='#8d9ba0';paper='#fbfaf6'
plt.rcParams.update({'text.color':ink,'axes.labelcolor':ink,'xtick.color':ink,'ytick.color':ink,'font.size':10,'axes.spines.top':False,'axes.spines.right':False})
def page(title,subtitle,size=(13,8)):
 f=plt.figure(figsize=size,facecolor=paper)
 f.text(.065,.927,title,weight='bold',fontsize=21)
 f.text(.065,.879,subtitle,fontsize=11)
 return f
def axis(f,rect):
 ax=f.add_axes(rect,facecolor=paper);ax.grid(alpha=.17);ax.set_axisbelow(True);return ax
def section(tris,pt,direction):
 # Intersect every straddling triangle with the vertical plane (no slab projection).
 n=np.array([-direction[1],direction[0]])
 q=tris[:,:,:2]-pt
 y=q@n
 ok=(y.min(1)<0)&(y.max(1)>=0)
 y=y[ok];x=np.stack([q[ok]@direction,tris[ok,:,2]],2)
 pieces=[]
 for i in range(3):
  j=(i+1)%3
  choose=(y[:,i]<0)!=(y[:,j]<0)
  t=y[choose,i]/(y[choose,i]-y[choose,j])
  pieces.append(np.c_[np.flatnonzero(choose),x[choose,i]+t[:,None]*(x[choose,j]-x[choose,i])])
 e=np.vstack(pieces);return e[e[:,0].argsort(),1:].reshape(-1,2,2)
def sectionLine(ax,tri,pt,d,col,lw=1.55,ls='solid'):
 seg=section(tri,pt,d)
 ax.add_collection(LineCollection(seg,colors=col,linewidths=lw,linestyles=ls))
shallow=outline({prefix+'GroundReserve':load(Path('studies/Recess.glb'))[1]['Study_Shallow_GroundReserve']})
def draw():
 oldpulses=rows(R/'recess-pulses.csv')
 assert len(oldpulses)==49 and np.allclose(np.array([[r['E'],r['N']] for r in oldpulses],float),xy[ix],atol=.000001,rtol=0)
 save('pulse-fit.csv','id U V H R3_inside candidate_inside shallow_inside',
      [[i,*uv[i],a[i,2],1,int(current.contains(sh.Point(xy[i]))),int(shallow.contains(sh.Point(xy[i])))] for i in ix])
 f=page('01    /    Southeast recess beneath R11','Tillett Hall    •    Airborne survey 18 April 2023    /    True mesh cuts and returns within ±0.45 m of each section',(15,9))
 ax=axis(f,[.07,.19,.39,.61]);ref=V[10]
 ax.set(aspect='equal',xlim=(-13,5),ylim=(-10,7),xlabel='Easting from v10 (m)',ylabel='Northing from v10 (m)')
 ax.fill(*(np.array(current.exterior.coords)-ref).T,color='#e8edea')
 for poly,clr,ls in [(ring,ink,'-'),(current,teal,'-'),(shallow,orange,'--'),(base,grey,':'),(r11,blue,':'),(r22,blue,':')]:
  ax.plot(*(np.array(poly.exterior.coords)-ref).T,color=clr,ls=ls,lw=1.65)
 ax.scatter(*(xy[a[:,3]==2]-ref).T,color=grey,s=4)
 ax.scatter(*(xy[deep]-ref).T,color=orange,s=16)
 ax.scatter(*(xy[idx]-ref),marker='*',s=145,color=ink,zorder=5)
 for j in (9,10,11):
  ax.annotate('v'+str(j),V[j]-ref,xytext=(7,5),textcoords='offset points',weight='bold')
 ax.annotate('N',xy=(3,6),xytext=(3,3.8),ha='center',arrowprops=dict(arrowstyle='->'))
 full=real(np.concatenate(list(m.values())))
 for h,(pt,d,lo,hi,label) in enumerate([(xy[idx],-u,-9,4,'A   /   NW through deepest return'),(en([69.4,-26.24]),v,-7,8,'B   /   NE across the step')]):
  st,en1=pt+lo*d-ref,pt+hi*d-ref
  ax.plot(*np.vstack([st,en1]).T,color=ink,ls='-.',lw=.9)
  for x,t in [(st,'AB'[h]),(en1,'AB'[h]+'′')]:
   ax.text(*x,t,weight='bold',ha='center',va='center',bbox=dict(color=paper,pad=1))
  z=axis(f,[.53,.545-.36*h,.415,.25])
  z.set(xlim=(lo,hi),ylim=(34.5,47.5),ylabel='H  /  NAVD88 m',xlabel='Signed station (m)')
  z.set_title(label,loc='left',weight='bold')
  s=(xy-pt)@d;mask=(abs((xy-pt)@[-d[1],d[0]])<=.45)&(s>=lo)&(s<=hi)
  for cat,col in [(1,'#bbb4a0'),(6,blue),(2,grey)]:
   msk=mask&(a[:,3]==cat);z.scatter(s[msk],a[msk,2],s=9,color=col,zorder=4)
  z.scatter(s[mask&deep],a[mask&deep,2],color=orange,s=20,zorder=6)
  sectionLine(z,real(prior[prefix+'GroundReserve']),pt,d,grey,1.2,':')
  sectionLine(z,full,pt,d,teal)
  sectionLine(z,fit[0],pt,d,ink)
  sectionLine(z,real(load(Path('studies/Recess.glb'))[1]['Study_Shallow_GroundReserve']),pt,d,orange,1.4,'dashed')
  if not h:z.axvline(0,ls=':',color=orange);z.scatter(0,a[idx,2],color=ink,marker='*',s=90,zorder=7)
 f.legend(handles=[Line2D([0],[0],color=col,label=name,ls=ls,lw=2) for name,col,ls in [('Ring / fit ground',ink,'-'),('Candidate',teal,'-'),('Shallow test',orange,'--'),('R11 + R22 / roof returns',blue,':')]]+[Line2D([],[],ls='',marker='o',color=c1,label=n) for c1,n in [(orange,'49 conflicts'),(grey,'Other ground'),('#bbb4a0','Class 1')]],ncol=7,loc='lower center',bbox_to_anchor=(.5,.055),frameon=False)
 f.text(.068,.025,'Star marks the deepest ground return. Orange dashed walls are a replacement study. An overhead return does not establish a route.')
 f.savefig('previews/Recess.png',dpi=155);plt.close(f)
if __name__=='__main__':draw()
