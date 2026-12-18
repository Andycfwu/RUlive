"""Proposed stations are local to independent architectural runs. No historical image coordinates."""
from entries import *
from pathlib import Path
import json,csv
# UV roof rim from the outer class 6 band. Shielded glazing and sill setbacks are estimates.
rim=-1.08
patio=Run([rim,42.28],[rim,21.9])
edge=lambda i:Run(uv[i+1],uv[i])
# Facing the building, x grows to the right, d is positive outward.
# Candidate keeps uncertain leaf counts as separate options in the study.
singles=[(42.28-35.65, .94),(42.28-30.98,.94)]
middle=edge(75)
trials=[
 ('patio_left',patio,*singles[0],-.68,35.26,1),
 ('patio_right',patio,*singles[1],-.68,35.26,1),
 ('crossing_west',edge(49),edge(49).w/2,1.78,-.49,35.26,2),
 ('crossing_east',edge(45),1.88,1.78,-.49,35.26,2),
 ('brick_middle',middle,middle.w/2,1.78,-.18,36.16,2)]
if __name__=='__main__':
 u,v,z,k=np.load('.work/H8D8.npy').T
 pts=np.c_[u[k==2],v[k==2]]
 rows=[]
 for name,f,x,w,d,h,n in trials:
  for side,dx in [('left',-w/2),('center',0),('right',w/2)]:
   for outward in [0,.10,1.0]:
    uv0=f.a+f.u*(x+dx)+f.v*(d+outward)
    E,N=uv0@R+O
    dist=np.linalg.norm(pts-uv0,axis=1)
    rows.append([name,side,outward,*uv0,E,N,h,dist.min(),z[k==2][dist.argmin()]])
 Path('.work/trials.json').write_text(json.dumps(rows))
 # Nominal patio coordination lines. All are site suggestions, including the slab under the balcony.
 plan=[]
 def line(name,pts,confidence):
  for i,(x,y,h) in enumerate(pts):
   e,n=np.array([x,y])@R+O
   plan.append([name,i,x,y,e,n,h,confidence])
 for label,x,w in [('left',35.65,.94),('right',30.98,.94)]:
  line(label+'_landing',[(a,b,35.26) for a,b in [(-.35,x-.90),(-.35,x+.90),(-1.95,x+.90),(-1.95,x-.90),(-.35,x-.90)]],'low trial')
  line(label+'_step_section',[(-1.95-j*.34,x,35.26-j*.145) for j in range(4)],'low test only')
 line('lower_patio',[(x,y,34.825) for x,y in [(-2.97,30.14),(-5.52,30.14),(-5.52,37.45),(-2.97,37.45),(-2.97,30.14)]],'medium floor low limits')
 line('low_wall_cap',[(x,y,35.52) for x,y in [(-3.05,30.00),(-5.69,30.00),(-5.69,37.64),(-3.05,37.64)]],'low returns mixed')
 line('lawn_tie',[(x,y,h) for x,y,h in [(-3,29,35.28),(-6.2,30,35.16),(-6.2,37.9,35.06),(-3,38.2,35.09)]],'medium local grade')
 Path('.work/plan.json').write_text(json.dumps(plan))
 # Reversible crossing apron limits. Width follows each modeled sidelight group.
 apron=[]
 for name,f,x,w,d,h,n in trials[2:4]:
  for side,dx in [('left',-1.21),('center',0),('right',1.21)]:
   for distance in (0,.1,1,1.75,2.5):
    p=f.a+f.u*(x+dx)+f.v*(d+distance)
    apron.append([name,side,distance,*p,*(p@R+O),h])
 f=edge(47)
 for side,x in [('left',.05),('center',f.w/2),('right',f.w-.05)]:
  for distance in (0,.1,1,1.75,2.5):
   p=f.a+f.u*x+f.v*(.27+distance)
   apron.append(['fixed_front',side,distance,*p,*(p@R+O),35.26])
 Path('.work/apron.json').write_text(json.dumps(apron))
