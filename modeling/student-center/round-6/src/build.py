from elevations import *
import sys
detail='--block' not in sys.argv
street,court=S.height,P.height
L,H,B=41.04,44.34,39.82
def wall(a,b,base,h):
 f=Run(a,b);s=f.slab;w=f.w
 x,y=(np.array(a)+b)/2
 if w<.001:return
 idx=index_run(f)
 if idx==63:return balcony()
 if idx==68 and w>8:return return_bay(f,h)
 if base==B and 23.87<x<23.89:
  s('Brick',0,w,B,h+.28,-.17,0)
  s('Cap',0,w,h+.28,h+.36,-.22,.04);return
 if base==B:
  s('Stone',0,w,B,h,-.16,0)
  s('Stone',0,w,h,h+.28,-.18,0)
  s('Cap',0,w,h+.28,h+.36,-.22,.04);return
 if not (abs(x-56.4)<.01 and w>12):
  s('Cap',0,w,h+.28,h+.36,-.22,.04)
  s('Stone',0,w,h,h+.28,-.18,0)
 if w>1:
  s('Hem',0,w,h+.358,h+.383,-.226,.046)
  s('Frame',0,w,h+.299,h+.36,.04,.052)
  for i in np.arange(1.85,w-.04,1.85):
   s('Bead',i,i+.019,h+.376,h+.393,-.237,.055)
 if base in (L,B):
  s('Ashlar',0,w,base,h,-.15,0);return
 if idx in [53,57,59,61]:return corner(f,idx,h)
 if idx in (45,49,51):return crossing(f,h,idx)
 if idx!=None and 69<=idx<=81:return wing(f,h,idx)
 if idx!=None and 3<=idx<=14:return service(f,h,idx)
 if detail and ((y>98 and w>14) or (25<y<26 and 58<x<63)):
  entry,mid=(S,23.35) if y>98 else (P,w/2)
  left,right=entry.opening
  if entry is S:
   # Recess the street elevation beneath the unchanged roof. Close at the two ends.
   edge=mid+1.77
   for l,r in [(0,mid+left),(mid+right,edge)]:
    s('Base',l,r,34,base,-recess-.26,-recess)
   s('Stone',0,.18,base,h,-recess,-.001)
   s('Base',0,.18,34,base,-recess,-.001)
   s('Stone',edge-.16,edge,base,h,-recess,.0)
   s('Base',edge-.16,edge,34,base,-recess,.0)
   s('Stone',edge,w,base,h,-.27,0)
   s('Base',edge,w,34,base,-.26,0)
   s('Ashlar',0,edge,h-.065,h-.002,-recess-.02,-.002)
   f.a=f.a-f.v*recess
   f.w=edge
   return facade(f,x,y,base,h)
  s('Base',0,mid+left,34,base,-.26,0)
  s('Base',mid+right,w,34,base,-.26,0)
 else:s('Base',0,w,34,base,-.2,0)
 if detail:return facade(f,x,y,base,h)
 if y>98 and w>12:
  s('Stone',0,w,base,h,-.2,0)
  s('Glass',.6,w-.5,base+.6,h-.95,0,.02)
  s('Red',w-6,w,base+3.45,base+4,-.1,5.7)
 elif x==56.4 and w>10:s('Brick',0,w,base,h,-.2,0)
 else:s('Stone',0,w,base,h,-.2,0)
for shape,h in [(low,L),(high,H),(bays,B)]:
 top(shape,h)
 for g in sh.get_parts(shape):
  for r in [orient(g).exterior,*orient(g).interiors]:
   for a,b in zip(r.coords,r.coords[1:]):
    x,y=(np.array(a)+b)/2
    inside=outline.boundary.distance(sh.Point(x,y))>.001
    if inside and h==B:continue
    if inside and h==L:
     if bays.distance(sh.Point(x,y))<.001:wall(a,b,B,h)
     continue
    wall(a,b,L if inside else street if y>86 else 36.1 if x<26 and y>46 else court,h)
def lantern(a,b,d,h,rise,base):
 f=Run(a,b);s=f.slab;w=f.w
 s('Base',-.02,w+.02,base-.21,base+.015,-d-.02,.02)
 # Folded sill masks the lower glass/parapet interface on the diagonal lantern.
 if a[0]>60:
  s('Fold',-.01,w+.01,base-.025,base+.405,.061,.086)
  s('Frame',-.02,w+.02,base+.394,base+.426,-.082,.109)
  for x in np.linspace(0,w,9):s('Edge',x-.02,x+.02,base-.023,base+.394,.086,.092)
 s('Green',-.85,w+.85,h-.36,h,-d-.7,.8,rise)
 # Shadowed folded metal returns on all four overhangs
 for a,b in [(-.84,-.014),(w+.014,w+.84)]:
  s('Fold',a,b,h-.395,h-.355,-d-.67,.79,rise)
  for v in np.arange(-d-.5,.79,1.27):
   s('Edge',a-.016 if a<0 else b,a if a<0 else b+.016,h-.37,h+.004,v,v+.017,rise)
 for a,b in [(-d-.69,-d),(0,.795)]:
  s('Fold',-.012,w+.012,h-.392,h-.354,a,b,rise)
  for u in np.arange(-.69,w+.80,1.15):
   c=a-.012 if a<0 else b
   s('Edge',u,u+.017,h-.35,h+.008,c,c+.018,rise)
 for c in [-d-.708,.79]:
  s('Green',-.86,w+.86,h-.055,h+.024,c,c+.026,rise)
  s('Edge',-.854,w+.854,h-.38,h-.343,c,c+.026,rise)
 if detail:
  for v in np.arange(-d+.3,.8,.64):s('Green',-.84,w+.84,h-.01,h+.033,v,v+.035,rise)
  s('Edge',-.86,w+.86,h-.39,h-.31,.79,.83,rise)
  for u in np.linspace(0,w,9):
   s('Edge',u-.033,u+.033,base,h-.36,-.05,.06)
  for v in np.linspace(-d,0,8):
   for u in [0,w]:s('Edge',u-.04,u+.04,base,h-.36+rise*v,v-.034,v+.034)
  for z in np.arange(base+.8,h-.38,.93):
   s('Frame',0,w,z,z+.05,0,.12)
   for u in [0,w]:s('Frame',u-.12,u+.12,z,z+.05,max(-d,(z+.36-h)/rise),0)
 for i,j in [(0,w)]:
  for k in range(8):
   s(['GlassTransom','GlassLow','GlassReturn','GlassTransom'][k%4],i+w*k/8,i+w*(k+1)/8,base,h-.36,-.2,0)
  for u in np.linspace(0,w,9):
   s('Bead',u-.017,u+.017,base,h-.36,.057,.071)
 s('Glass',0,w,base,h-.36-d*rise,-d,-d+.2)
 for u in [0,w]:
  p=[f.pt(u,v,z) for v,z in [(0,base),(-d,base),(-d,h-.36-d*rise),(0,h-.36)]]
  face('GlassReturn',p if u else p[::-1])
  s('Hem',u-.039,u+.039,h-.448,h-.36,-d,0,rise)
  for v in np.linspace(-d,0,8):
   s('Fold',u-.049,u+.049,base,h-.38+rise*v,v-.012,v+.012)
lantern([35.4,98.7],[35.4,86],11,46.58,.265,L)
lantern([0,0],[13.2,0],13,49.05,.225,H)
lantern(uv[20],uv[19],11.5,48.819,.27148,H)
if detail:
 # roof strips, housing and low plaza colonnade
 f=Run([0,0],[1,0]);s=f.slab
 for v,end in [(35.4,48.4),(50.5,70),(65.5,68),(80,65)]:
  s('Cap',31,end,L,L+.46,-v-2,-v+2)
  for side in [-1,1]:
   a,c=sorted([-v,-v+side*2])
   s('Roof',31,end,L+.67-side*v*.115,L+.75-side*v*.115,a,c,-side*.115)
   for u in [31,end-.08]:s('Frame',u,u+.08,L+.46,L+.73,a,c)
  s('Cap',31,end,L+.46,L+1.38,-v-1.97,-v-1.85)
  for i in np.arange(31,end-1,1.5):s('Frame',i,i+.045,L+.46,L+.53,-v-2,-v+2)
  # Raised edge, metal drip and standing seams on the two slopes
  for side in [-1,1]:
   a,c=sorted([-v,-v+side*2])
   for u in np.arange(31,end-.04,1.22):
    q=L+.75-side*v*.115
    s('Cap',u,u+.035,q-.003,q+.029,a,c,-side*.115)
   y=-v+side*2
   s('Bead',31,end,L+.36,L+.53,y-.04,y+.04)
  s('Cap',30.98,end+.02,L+1.38,L+1.426,-v-2.01,-v-1.81)
  s('Hem',31,end,L+.72,L+.78,-v-.04,-v+.04)
 s('Roof',4,14,H,47.48,-37,-33)
 s('Cap',4,14,47.48,47.58,-37,-33)
 s('Roof',48,60,L,42.51,-91,-89)
 # The GIS arc survives as a thin dark drip, behind the sightline of the sign.
 arc=Polygon(uv[23:37])
 top(arc,41.17,'Hem')
 top(arc,41.12,'Base',True)
 for a,b in zip(uv[23:36],uv[24:37]):
  run=Run(a,b);run.slab('Hem',0,run.w,41.12,41.17,-.018,.012)
 # Arcade frame. Upper walkway is excluded. Lights and base collars from historic obliques.
 for i,u in enumerate(np.linspace(28,69,10)):
  s('Stone',u-.23,u+.23,35.78,39.925,-4.48,-4)
  s('Base',u-.25,u+.25,34,35.78,-4.5,-3.98)
  s('Hem',u-.245,u+.245,35.78,35.806,-4.491,-3.989)
  s('Bead',u-.236,u+.236,39.86,39.92,-4.496,-3.984)
  if u<54:
   attach=-9.51 if 31.61<u<39.55 else -8.06
   s('Cap',u-.15,u+.15,39.57,39.9,attach,-4.45)
   s('Hem',u-.163,u+.163,39.89,39.922,attach,-4.41)
  if i>=7:
   for side in [-1,1]:
    a=-4.24+side*.218
    c=a+side*.31
    tube(f,'Dark',(u,a,39.21),(u,c,39.21),.028)
    tube(f,'Dark',(u,c,39.16),(u,c,39.34),.058)
    tube(f,'Lens',(u,c,39.34),(u,c,39.55),.081)
    tube(f,'Frame',(u,c,39.55),(u,c,39.58),.224)
 s('Stone',27,69.25,39.92,40.84,-4.53,-3.95)
 s('Cap',27,69.25,40.84,40.92,-4.57,-3.92)
 s('Hem',27,69.25,40.92,40.944,-4.58,-3.91)
 for x in np.arange(28,69.2,1.52):
  s('Bead',x,x+.023,40.944,40.957,-4.59,-3.90)
extra_roofs()
fixed_crossing()
lawn()
save(maps() if detail else {})
