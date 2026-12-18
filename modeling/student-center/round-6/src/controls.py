"""Proposed stations are local to independent architectural runs. No historical image coordinates."""
from entries import *
from pathlib import Path
import json,csv
# UV roof rim from the outer class 6 band. Shielded glazing and sill setbacks are estimates.
rim=-1.08
patio=Run([rim,42.28],[rim,21.9])
edge=lambda i:Run(uv[i+1],uv[i])
# Facing the building, x grows to the right, d is positive outward.
# Independent facade stations. Heights adjustable except accepted controls.
singles=[(6.36, .94),(11.32,.94)]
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
if __name__=='__main__':
 out=[]
 for key,f,x,d,h in [('recess',edge(3),.985,-1.419,35.69)]+[('pier',S,x,1.62,34.8) for x in (3.86,6.18,8.5)]:
  p=f.a+f.u*x+f.v*d;out.append([key,x,d,*(p@R+O),h])
 Path('.work/feet.json').write_text(json.dumps(out))
