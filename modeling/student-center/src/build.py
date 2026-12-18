from detail import *
import sys
detail='--block' not in sys.argv
street,court=S.height,P.height
L,H,B=41.04,44.34,39.82
def wall(a,b,base,h):
 f=Run(a,b);s=f.slab;w=f.w
 x,y=(np.array(a)+b)/2
 if w<.001:return
 if base==B:
  s('Stone',0,w,B,h,-.16,0)
  s('Stone',0,w,h,h+.28,-.18,0)
  s('Cap',0,w,h+.28,h+.36,-.22,.04);return
 s('Cap',0,w,h+.28,h+.36,-.22,.04)
 s('Stone',0,w,h,h+.28,-.18,0)
 if base in (L,B):
  s('Stone',0,w,base,h,-.15,0);return
 if detail and ((y>98 and w>14) or (25<y<26 and 58<x<63)):
  entry,mid=(S,23.35) if y>98 else (P,w/2)
  left,right=entry.opening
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
 s('Green',-.85,w+.85,h-.36,h,-d-.7,.8,rise)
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
  s('Glass',i,j,base,h-.36,-.2,0)
 s('Glass',0,w,base,h-.36-d*rise,-d,-d+.2)
 for u in [0,w]:
  p=[f.pt(u,v,z) for v,z in [(0,base),(-d,base),(-d,h-.36-d*rise),(0,h-.36)]]
  face('Glass',p if u else p[::-1])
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
 s('Roof',4,14,H,47.48,-37,-33)
 s('Cap',4,14,47.48,47.58,-37,-33)
 s('Roof',48,60,L,42.51,-91,-89)
 # lower curved eyebrow at the plaza
 arc=Polygon(uv[23:37])
 top(arc,41.49,'Cap')
 top(arc,41.25,'Base',True)
 for a,b in zip(uv[23:36],uv[24:37]):
  run=Run(a,b);run.slab('Cap',0,run.w,41.25,41.49,-.03,.04)
 for u in np.linspace(28,69,10):
  s('Stone',u-.23,u+.23,34,40.35,-4.48,-4)
  s('Base',u-.25,u+.25,34,35.78,-4.5,-3.98)
  if u<54:s('Cap',u-.15,u+.15,39.57,39.9,-9.6,-4.45)
 s('Stone',27,69.25,39.92,40.84,-4.53,-3.95)
 s('Cap',27,69.25,40.84,40.92,-4.57,-3.92)
save(maps() if detail else {})
