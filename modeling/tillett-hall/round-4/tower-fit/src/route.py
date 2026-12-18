"""E cut, ground and sightline checks in reopened triangle coordinates."""
from measure import *
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.patches import Polygon as Patch
from matplotlib.collections import LineCollection
def localmesh(parts):
 out={}
 for key,t in parts.items():
    q=real(t)
    q[:,:,:2]=local(q[:,:,:2])
    out[key[len(prefix):]]=q
 return out
A,D=map(localmesh,(prior,m))
def section(parts,h=38):
 out={}
 for key,t in parts.items():
    a=t[(t[:,:,2].min(1)<h)&(t[:,:,2].max(1)>=h)]
    if len(a)==0:continue
    b=np.roll(a,1,axis=1);i=(a[:,:,2]<h)!=(b[:,:,2]<h)
    a,b=a[i],b[i]
    pts=a+(b-a)*((h-a[:,2])/(b[:,2]-a[:,2]))[:,None]
    out[key]=sh.multilinestrings(pts[:,:2].reshape(-1,2,2))
 return out
def obstruction(t,area):
 relevant=t[(t[:,:,2].min(1)<39.64)&(t[:,:,2].max(1)>36.30)]
 return bool(len(relevant) and sh.intersects(sh.polygons(relevant[:,:,:2]),area).any())
corridors={'approach':sh.box(-3,-9.88,12.89,-7.51),'left':sh.box(11.25,-8.78,12.89,0.0),'right':sh.box(11.25,-12.12,12.89,-8.4)}
results={'scope':'Building headroom only. Left toward Lucy Stone, right to 53. No straight route across the grass to the roundabout.'}
for lab,geom in corridors.items():
 results[lab]={}
 for rev,parts in [('original',A),('revised',D)]:
    results[lab][rev]=[key for key,t in parts.items() if obstruction(t,geom)]
 assert not results[lab]['revised']
assert not any(results[k]['original'] for k in corridors)
# Exact intersecting wall segments at one eye height, up to but excluding the frames.
segs=section(D)
for name,eye,target in [('1034',[77.5,-20.1],[67.41,-24.82]),('1035',[96,-32.75],[67.41,-24.82]),('1035 second pair',[96,-32.75],[67.41,-26.78])]:
 ray=sh.LineString([eye,target])
 results[name]=[key for key,t in segs.items() if t.intersects(ray)]
 assert not results[name]
# Current master and earlier expanded ground. No interpolated underside or artificial pavement.
combined=terrain_data(Path('../../../../master-round-7-combined/assets/Livingston.glb'))
for name,geom in corridors.items():
 x,y,X,Y=geom.bounds
 grid=np.array(np.meshgrid(np.linspace(x,X,1+int(np.ceil((X-x)*10))),np.linspace(y,Y,1+int(np.ceil((Y-y)*10))))).reshape(2,-1).T
 top=[]
 for t in D.values():
    a=t[(t[:,:,2].min(1)>=39.64)&(t[:,:,2].min(1)<40.1)]
    if len(a):
        a=a[sh.intersects(sh.polygons(a[:,:,:2]),geom)]
        if len(a):top.append(a[:,:,2].min())
 results[name]['ceiling']=min(top)
 for label,site in [('R6',fit),('combined',combined)]:
    z,names=heights(site,en(grid))
    results[name][label]=dict(samples=len(z),missing=int(np.isnan(z).sum()),low=np.nanmin(z),high=np.nanmax(z),clearance=min(top)-np.nanmax(z),ground=sorted(set(names)))
pts=[]
for key in ('Plaque53','WalkPosts'):
 t=real(m[prefix+key])
 for h in np.unique(t[:,:,2]):
    if h>36.42:continue
    a=t[((t[:,:,2]==h).all(1))&(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])[:,2]<0)]
    if not len(a):continue
    for poly in sh.get_parts(sh.union_all(sh.polygons(a[:,:,:2]))):
        xy=np.array([poly.centroid.coords[0],*poly.exterior.coords[:-1]])
        uv=local(xy)[0]
        if poly.area<.082 or uv[0]>16:continue
        z,lab=heights(combined,xy)
        pts.append([key,*uv,h,*np.round((h-np.array([z[0],z.max(),z.min()]))*1000,2),lab[0]])
save('combined-feet.csv','mesh U V foot_H centre_mm lowest_mm highest_mm site',pts)
# Determine the material under the forward sightline. No walk across grass.
stations=np.arange(16.5,46.51,.25)
z,labels=heights(combined,en(np.c_[stations,np.full_like(stations,-8.78)]))
save('forward.csv','U V H combined_surface',[[x,-8.78,h,l] for x,h,l in zip(stations,z,labels)])
runs=[]
for x,lab in zip(stations,labels):
    if not runs or runs[-1][2]!=lab:runs.append([x,x,lab])
    else:runs[-1][1]=x
assert any('Lawn' in a[2] for a in runs)
results['ahead']=dict(use='Sightline only. No direct pedestrian link.',samples_U=runs,V=-8.78)
print(results)
Path('route.json').write_text(json.dumps(results,indent=2))
ink='#17364a';rust='#ad4923';green='#006c60';paper='#fffef9'
fig,ax=plt.subplots(figsize=(12,7.8),facecolor=paper)
fig.subplots_adjust(left=.03,right=.97,top=.86,bottom=.125)
fig.text(.045,.922,'Tillett Hall   /   Entrance E from Carr',fontsize=21,color=ink,weight='bold')
fig.text(.046,.874,'Turn left toward Lucy Stone. Turn right for 53 Avenue E. The view ahead opens onto the circle and grass.',color=ink,fontsize=11.4)
ax.set(aspect='equal',xlim=(-8,49),ylim=(-16.8,17.4),facecolor='#d4e3ce')
from matplotlib.collections import PolyCollection
site,tree,names,polys=combined
ii=tree.query(sh.Polygon(en(np.array([[-9,-17],[51,-17],[51,18],[-9,18]]))),predicate='intersects')
tri=local(site[ii,:,:2])
ax.add_collection(PolyCollection(tri[['Walk' in x for x in names[ii]]],facecolor='#fff9e9',edgecolor='face',lw=.3))
ax.fill(*P.exterior.xy,color='#d5e3ea')
ax.plot(*P.exterior.xy,ls='--',color='#607c90',lw=1.3)
for key,ls in segs.items():
    ax.add_collection(LineCollection([np.asarray(line.coords) for line in sh.get_parts(ls)],colors=green if key=='Plaque53' else ink,lw=3 if key=='Plaque53' else 1.7))
ax.set_xticks([]);ax.set_yticks([])
for sp in ax.spines.values():sp.set_visible(False)
def label(x,y,s,c=ink,size=11):
    ax.text(x,y,s,weight='bold',color=c,ha='center',va='center',fontsize=size,bbox=dict(facecolor=paper,edgecolor='none',pad=2.7,alpha=.96))
for a,b in [((-6,-8.78),(12.07,-8.78)),((12.07,-8.78),(12.07,4.8)),((12.07,-8.78),(12.07,-12.0))]:
    ax.annotate('',xy=b,xytext=a,arrowprops=dict(arrowstyle='-|>',mutation_scale=14,color=green,lw=2.65))
ax.scatter([12.07],[-8.78],s=38,c=green)
label(-4.1,-7,'Carr steps')
label(12.1,6.55,'Left toward Lucy Stone',green)
label(11.9,-14.47,'Right to 53 Avenue E',green)
label(39.4,10,'Roundabout')
label(24.7,1.4,'Grass')
label(34,-6.15,'No direct walk ahead',rust)
ax.plot([16.9,29],[-8.78,-8.78],color=rust,ls=':',lw=2)
ax.scatter([29],[-8.78],marker='x',s=87,lw=2.6,c=rust)
ax.text(-4.65,15.47,'N',color=ink,weight='bold')
ax.annotate('',xy=(-4.5,14.95),xytext=(-2.4,11.95),arrowprops=dict(arrowstyle='->',color=ink,lw=1.5))
fig.text(.043,.069,'Blue shows the building footprint. Cream and green show walks and lawn in the combined model.',color=ink,fontsize=10)
fig.text(.043,.037,'Arrows show approximate turns only. Paving under the tower and the exact path edges still need field ties.',color=ink,fontsize=10)
fig.savefig('previews/Plan.png',dpi=140)
