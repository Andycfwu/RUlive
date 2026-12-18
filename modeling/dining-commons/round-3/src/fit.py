"""Clip coincident horizontal domains and minimize the vertical interval at their vertices."""
from intersect import *
from controls import *
from collections import Counter
import terrain
strip=box(-8,-18.5,8,-9)
def select(t,n):
 mask=(t[:,:,2].min(1)>32)&(t[:,:,0].max(1)>-8)&(t[:,:,0].min(1)<8)&(t[:,:,1].max(1)>-18.5)&(t[:,:,1].min(1)<-9)
 poly=sh.polygons(t[mask,:,:2]);pick=sh.intersects(poly,strip)
 return t[mask][pick],n[mask][pick],sh.intersection(poly[pick],strip)
def heights(t,xy):
 a,b,c=t
 return a[2]+(xy-a[:2])@np.linalg.solve([b[:2]-a[:2],c[:2]-a[:2]],[b[2]-a[2],c[2]-a[2]])
def limit(host,path,label):
 terrain.master=host
 G,ng,pg=select(*load())
 B,nb,pb=select(*whole(path))
 covered=sh.union_all(pg).area
 assert abs(covered-152)<.0001
 bound=B[:,:,2].min()-G[:,:,2].max()
 print(label, 'all ground triangles',len(G),Counter(ng.tolist()),'coverage',covered,'overhead XY',sh.union_all(pb).area)
 print('conservative extreme ground',ng[G[:,:,2].max(1).argmax()],G[:,:,2].max(),'min overhead',nb[B[:,:,2].min(1).argmin()],B[:,:,2].min(),'bound',bound)
 # All horizontal faces. All nonhorizontal trim edges in the strip are bounded by these planar bottoms.
 choose=(np.ptp(B[:,:,2],axis=1)<1e-6)&(sh.area(pb)>1e-10)
 assert abs(sh.union_all(pb[choose]).area-sh.union_all(pb).area)<.0001
 print('horizontal overlay triangles',sum(choose))
 samples=0;best=[999];count=0
 tree=sh.STRtree(pg)
 for i in np.where(choose)[0]:
  for j in tree.query(pb[i],predicate='intersects'):
   if pg[j].area<1e-10:continue
   coords=sh.get_coordinates(pg[j]&pb[i])
   if len(coords)==0:continue
   count+=1;samples+=len(coords)
   low=heights(G[j],coords);high=heights(B[i],coords)
   k=(high-low).argmin()
   if high[k]-low[k]<best[0]:
    best=[high[k]-low[k],*coords[k],*en(coords[k]),low[k],ng[j],high[k],nb[i]]
 print('XY intersections',count,'vertices incl closure',samples,'minimum',best)
 assert best[0]>=bound-1e-5
 return [label,covered,len(G),sum(choose),count,samples,bound,*best]
data=[limit(base_master,'../round-2/bridge/model.glb','Round5+R2'),limit(master,'bridge/model.glb','Fit+R3')]
write('bridge/clearance.csv','context area_m2 terrain_triangles horizontal_triangles pairs vertex_tests lower_bound minimum U V E N ground_H ground beam_H overhead',data)
ground=Hits(*load())
out=[]
for row in read('../../../master-round-6-fit/assets/ties.csv'):
 if not row['point'].startswith(('Club ','Dining ')):continue
 point=np.array([float(row[k]) for k in ('E','N')])
 z,name=ground((point-O)@R.T)
 out.append([row['point'],*point,row['target_H'],row['round5_H'],row['trial_H'],z,(z-float(row['target_H']))*1000,name])
 assert abs(float(row['trial_H'])-z)<.00001
 if len(row['point'].split())==2:assert abs(z-float(row['target_H']))<.000001
assert len(out)==36
write('bank-check.csv','probe E N target_H Round5_H listed_fit_H sampled_fit_H fit_minus_target_mm surface',out)
# A design envelope, without shared paving, planting or props.
f=doors['Dining'];sites=[]
def hint(label,kind,points,ref,notes):
 for i,p in enumerate(points):
  h,n=ground(p)
  sites.append([label,kind,i+1,*p,*en(p),h,n,ref,'low',notes])
def local(label,kind,p,notes):
 hint(label,kind,[f.point(x,y) for x,y in p],'0931',notes)
local('Dining brick','polygon',[(-2.78,0),(2.78,0),(2.78,9.1),(-2.78,9.1)],'start with expanded tie envelope, check outer lawn strip and concrete edge')
local('racks','points',[(-4.13,8.18),(4.13,8.18)],'on concrete shoulder each side of brick, verify centers and orientation')
local('planters','points',[(-2.93,.83),(2.93,.83)],'flank side lights, verify clearances')
for k in (-1,1):
 local(('left' if k==-1 else 'right')+' planting','line',[(k*3.87,1.64),(k*4.19,6.93)],'shrub extent alongside brick, hold tree and bollard stations')
hint('arcade brick','polygon',[(-2.5,-24.16),(-8.85,-24.14),(-8.85,-27.43),(-19.98,-27.51),(-19.98,-23),(-8.55,-23),(-2.5,-21.23)],'0933','trace only, confirm return depth and concrete border')
hint('arcade shrubs','line',[(-8.91,-22.26),(-19.79,-22.29)],'0933','lawn side of outer row, verify bollards and short end')
hint('cross walk','line',[(.48,-23.78),(.48,-17.15)],'0933','route cue toward concrete, field-locate brick edges')
write('master-site.csv','feature type vertex U V E N existing_fit_H surface source confidence action',sites)
# Distinct footprints. Check separations from all low hall supports instead of counting silhouettes.
feet=[]
for row in read('bridge/posts.csv'):
 u,v=float(row['U']),-float(row['s']);d=float(row['foot_width'])/2
 feet.append(box(u-d,v-d,u+d,v+d))
g=Run(q[48],q[47])
for station in np.linspace(.26,g.w-.33,4):
 p=np.array(g.pt(station,-.27,35)[:2])
 poly=Polygon([p+g.u*x+g.v*y for x,y in [(-.295,-.295),(.295,-.295),(.295,.295),(-.295,.295)]])
 dist=min(poly.distance(f) for f in feet)
 print('R12 independent foot',p,en(p),'nearest bridge foot gap',dist,'surface',ground(p))
 assert dist>0
