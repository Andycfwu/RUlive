"""Check named areas without pooling upper cells from separate wings."""
from controls import *
from plan import zones,patch
out=[]
for axis,cut,k in [('N',452.375,'R01'),('E',448.311,'R03'),('E',448.311,'R06')]:
 for window in (2,3,4):
  for side in [-1,1]:
   d=(q[:,int(axis=='N')]-cut)*side
   h=q[(ids==k)&(d>0)&(d<=window),2]
   out.append([k,axis,cut+origin[int(axis=='N')],window,side,len(h),*np.round(np.percentile(h,[10,50,90]),4)])
table('seams.csv','patch axis cut window side cells p10 median p90',out)
data=rows(R/'roof-probes.csv')
x,y,h,top,z=np.array([[float(r['E'])-155000,float(r['N'])-187000,float(r['observed']),float(r['highest']),float(r['intended'])] for r in data]).T
patches=np.array([r['patch'] for r in data]);out=[]
for group,area in {**zones,'ElbowB':zones['B']&sh.box(491,452.375,550,500),'LongB':zones['B']&sh.box(491,370,550,452.375),'NeckSpan':Polygon(v[[91,92,102,103]])}.items():
 k=patch.get(group,'R04' if group=='NeckSpan' else 'R01')
 sel=sh.contains_xy(area,x,y)&(patches==k)
 out.append([group,k,round(area.area,2),int(sel.sum()),*np.round(np.percentile(h[sel],[10,50,90]),4),int((abs(top[sel]-h[sel])<.2).sum()),int((abs(z[sel]-h[sel])<.2).sum())])
table('sections.csv','area level area_m2 same_patch_centres p10 p50 p90 top_ok part_ok',out)
