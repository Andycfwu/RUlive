from components import *
from trim import partition
import sys
study="--study" in sys.argv
def band_depth(f,a,b,h,d):
 f.slab('Joint',a,b,h,h+.011,d-.02,d+.001)
def avenue():
 g=doors['Avenue'];s=g.slab
 a,b=bank(g,'Avenue')
 for l,r in [(0,a),(b,g.w)]:
  s('Stone',l,r,32,39.35,-.3,-.01)
 # Black suspended sign face with a projecting rim in front of the transom.
 s('Stone',a,b,38.48,39.36,-.27,-.05)
 s('Recess',a,b,37.985,38.51,.115,.152)
 for z in (37.98,38.506):s('Hem',a-.02,b+.02,z,z+.016,.11,.166)
 sign(g,a+.12,b-.12,38.151,.178,.161,'AVENUE EATS')
 s('Gasket',.04,.45,38.91,38.98,-.045,.14)
def carr(f):
 avenue()
 w=f.w;s=f.slab
 # Two consecutive recesses lead to the distinct Avenue Eats entry.
 g=doors['Carr'];a,b=bank(g,'Carr')
 for i in range(5):
  l=i*w/5;r=l+w/5
  if i>=3:
   s('Split',l,r,32,35.84,-2.95,-2.68)
   s('Stone',l,r,35.84,39.36,-2.95,-2.69)
   for h in (36.84,37.98,39.12):band_depth(f,l,r,h,-2.68)
   s('Panel',l,r,39.29,39.38,-2.68,-.21)
   if i==3:
    x=(l+r)/2
    s('Hem',x-.06,x+.06,37.38,37.61,-2.70,-2.45)
    s('Light',x-.086,x+.086,37.59,37.91,-2.63,-2.46)
    s('Aluminum',x-.23,x+.23,37.91,37.935,-2.68,-2.29)
   else:
    s('Hem',w-.13,w-.037,35.39,39.824,.265,.371)
    s('Cap',w-.14,w-.027,35.29,35.42,.26,.398)
  elif i!=1:
   plinth(f,l,r,35.405)
   glass(f,l+.06,r-.06,35.405,39.31,2,6,-.46,.005,1)
  else:
   for u,v in [(l,a),(b,r)]:
    g.slab('Base',u,v,32,35.39,-.21,.06)
    glass(g,u,v,35.39,38.46,1,5,-.15,.032,0)
   glass(g,l,r,38.485,39.31,2,1,-.14,.05,0)
  s('Stone',l,r,39.334,39.92,-.63,.055)
 for x in np.linspace(.16,w-.16,6):
  pier(f,x,39.84,35.83,.52,-.07);dining_light(f,x,37.46,.19)
 s('Cap',-.05,w+.05,39.9,40.02,-.61,.134)
def beck(f,h1,h2):
 if abs(f.w-22.25)<.3:
  # 0971 two full-height narrow ground lights below continuous horizontal rails.
  s=f.slab;w=f.w
  a,b=.49,w-.49
  for u,v in [(0,a),(b,w)]:s('Stone',u,v,32,43.18,-.59,0)
  ends=[a,w*.271-.43,w*.271+.43,w*.728-.43,w*.728+.43,b]
  for i,(u,v) in enumerate(zip(ends,ends[1:])):
   if i%2:
    plinth(f,u,v,35.34)
    glass(f,u,v,35.34,37.63,1,1,-.42,.075)
    for x in [u,v]:s('Silver',x-.047,x+.047,35.31,37.69,.027,.087)
    glass(f,u,v,37.69,43.18,1,9,-.42,.075)
   else:
    plinth(f,u,v,35.82)
    glass(f,u,v,35.82,43.18,round((v-u)/1.45),12,-.42,.075)
  s('Stone',0,w,43.18,44.14,-.59,0)
  glass(f,0,w,44.14,min(h1,h2)-.41,10,2,-.63,-.36,1)
  wedge(f,0,w,min(h1,h2)-.41,h1,h2,'Fold',-.69,-.15)
  for i in np.arange(.49,w,4.49):
   s('Fold',i-.127,i+.127,45.88,46.49,-.62,1.55)
   s('Green',i-.15,i+.15,45.88,45.96,-.64,1.56)
  for x in [w*.285,w*.71]:
   s('Panel',x-.22,x+.22,43.06,43.19,-.25,.19)
   for y in [-.12,.06]:s('Light',x-.05,x+.05,43.05,43.06,y,y+.09)
  return
 s=f.slab;w=f.w
 # Keep a recessed upper row separated by fascia. Do not carry this treatment onto the parking wall.
 bays=max(2,round(w/6.5))
 for j,(a,b) in enumerate(zip(np.linspace(0,w,bays+1),np.linspace(0,w,bays+1)[1:])):
  l=a+.32;r=b-.32
  plinth(f,a,b,35.64)
  for x,y in [(a,l),(r,b)]:s('Stone',x,y,35.64,43.18,-.54,0)
  glass(f,l,r,35.64,39.32,4,5,-.42,.075)
  s('Stone',l,r,39.32,40.21,-.54,0)
  glass(f,l,r,40.21,42.80,4,3,-.37,.046,1)
  s('Stone',l,r,42.8,43.18,-.54,0)
 s('Ashlar',0,w,43.18,44.10,-.52,.013)
 glass(f,0,w,44.10,min(h1,h2)-.41,2*bays,2,-.635,-.36,1)
 wedge(f,0,w,min(h1,h2)-.41,h1,h2,'Fold',-.69,-.15)
 for i in np.arange(.49,w,4.49):
  s('Fold',i-.127,i+.127,45.88,46.49,-.62,1.55)
  s('Green',i-.15,i+.15,45.88,45.96,-.64,1.56)
def back(f,k,h):
 if k is not None and 12<=k<=28:
  # Continuous removable infill with stock returns, no fenestration schedule.
  if study and f.w>3.45:return trial_back(f,k,h)
  bottom=34.09 if k<=24 else 35.49
  plinth(f,0,f.w,bottom)
  f.slab('Stone',0,f.w,bottom,h,-.37,0)
  for z in np.arange(bottom+1.56,h-.1,1.61):band(f,0,f.w,z)
  return
 trial_back(f,k,h)
def trial_back(f,k,h):
 # Editable provisional infill on screened and unobserved faces. No assumed service leaves.
 s=f.slab;w=f.w
 bottom=34.09 if k in (12,13,14,15,16,17,18,19,20,21,22,23,24) else 35.49
 plinth(f,0,w,bottom)
 if k in (12,14,15,21):
  count={12:4,14:3,15:3,21:2}[k]
  for j in range(count):
   l=j*w/count;r=(j+1)*w/count
   a=l+.56;b=r-.71
   for x,y in [(l,a),(b,r)]:s('Stone',x,y,bottom,h,-.42,0)
   s('Ashlar',a,b,bottom,35.72,-.38,-.09)
   s('Base',a,b,35.72,35.84,-.42,.018)
   # These panels reserve unverified apertures without adding operable doors.
   if (j,k) in [(0,14),(1,15),(0,21)]:
    s('Ashlar',a,b,35.84,38.78,-.42,-.18)
    grille(f,a+.36,b-.36,37.51,38.44,-.115)
   else:glass(f,a,b,35.84,38.78,4,4,-.34,.016,1)
   s('Stone',a,b,38.78,h,-.37,0)
  band(f,0,w,39.08)
 else:
  s('Stone',0,w,bottom,h,-.35,0)
  for z in np.arange(bottom+1.56,h-.1,1.61):band(f,0,w,z)
  if w>2.7 and k in [18,19,20,25,26,27]:
   grille(f,.41,w-.41,40.32,41.57,.015)
def side(f,i,k,base,h1,h2):
 w=f.w;s=f.slab;h=min(h1,h2)
 if k==None:
  if i==2 and w>5:
   # Glazed clerestory above the spine. Slope follows NW survey only.
   z=45.5 if base>43 else 44.03
   s('Ashlar',0,w,base,z,-.21,0)
   glass(f,0,w,z,h1-.42,max(4,round(w/1.62)),max(2,round((h-z-.42)/1.15)),-.19,.014,2,(h2-h1)/w)
   # IMG_0931 and P02. Short dark screen on the high return right of the court.
   if abs(f.a[0])<.01 and abs(f.a[1]+95.52)<.05:
    grille(f,w-5.95,w-2.09,45.57,46.39,.095)
   wedge(f,0,w,h-.42,h1,h2,'Fold',-.20,-.175)
   return
  if i==3:
   s('Ashlar',0,w,base,49.98,-.22,0)
   glass(f,0,w,49.98,51.49,6,2,-.16,.036,1)
   s('Green',0,w,51.49,h,-.24,0);return
  wedge(f,0,w,base,h1-(.12 if i==2 else 0),h2-(.12 if i==2 else 0),'Ashlar')
  if i==1 and w>9:
   for x in np.arange(1.91,w-1.3,6.02):grille(f,x-.87,x+.87,41.12,42.37)
  return
 if i in (0,1) and k not in [52,10,9,11]:cap(f,0,w,h)
 if k==2:return portal('Dining')
 if k==32:return portal('Club')
 if k==10:return carr(f)
 if i==4:
  if k==6:
   plinth(f,0,w,36.03)
   s('Stone',0,w-.94,36.03,43.36,-.31,0)
   for z in (37.24,38.88,40.52,42.16):band(f,0,w-.94,z)
   glass(f,w-.94,w,36.03,43.36,1,9,-.31,.015)
   # Small horizontal wall fixture beside the stair in P02, V01 and 0931.
   s('Hem',2.76,3.02,37.78,38.035,0,.101)
   s('Gasket',2.73,3.05,37.795,38.027,.101,.186)
   for u in [2.746,3.009]:s('Lantern',u,u+.029,37.806,38.018,.186,.19)
   glass(f,0,w,43.36,h-.34,5,2,-.19,.069,1)
  else:
   l,r=(0,w-1.2) if k==7 else (.6,w)
   plinth(f,0,w,36.67)
   if l>0:s('Stone',0,l,36.67,h,-.26,0)
   if r<w:
    s('Stone',r,w,36.67,43.35,-.29,0)
    glass(f,r,w,43.35,h2-.34,1,2,-.19,.071,2)
   slope=(h2-h1)/w
   glass(f,l,r,36.67,h1+slope*l-.34,5 if k==7 else 6,7 if k==7 else 9,-.182,.118,2,slope,True)
   for x in (l,r):s('Fold',x-.055,x+.055,36.65,h1+x*slope,-.23,.046)
  # Sloping head trim remains above the raked lights.
  for a,b in zip(np.linspace(0,w,21),np.linspace(0,w,21)[1:]):
   z=lambda x:h1+(h2-h1)*x/w
   wedge(f,a,b,min(z(a),z(b))-.351,z(a),z(b),'Fold',-.29,.019)
  return
 if i==3:
  if k==29:
   plinth(f,0,w,35.64)
   s('Stone',0,w,35.64,h,-.31,0)
   for y0,y1 in [(35.95,39.31),(40.21,42.8)]:
    grille(f,.37,w-.36,y0,y1,.015)
   return
  plinth(f,0,w,35.8)
  s('Stone',0,w,35.8,h,-.28,0)
  for z in (39.57,42.71,46.34,49.29):band(f,0,w,z)
  return
 if i==2 and k in (29,39,41):return beck(f,h1,h2)
 if i==2:
  back(f,k,44.08);wedge(f,0,w,44.08,h1-.115,h2-.115,'Ashlar');return
 if i==5:
  s('Stone',0,w,39.24,39.88,-.32,0);cap(f,0,w,39.88)
  return
 if k==52:
  # Closed end plane behind bridge. The link owns its own soffit and sidelights.
  s('Split',0,w,32,35.92,-.3,0)
  s('Stone',0,w,35.92,44.08,-.27,0)
  return
 if k==8 and i==1:
  plinth(f,0,w,35.91)
  glass(f,0,w,35.91,39.57,1,5,-.33,.035,1)
  s('Stone',0,w,39.57,h,-.34,0)
  return
 if k in [0,1,5,51]:
  plinth(f,0,w,35.85)
  if k==5:
   # Left return behind the stair. No opening through the bank.
   s('Stone',0,.12,35.85,39.6,-.476,0)
   s('Stone',w-.12,w,35.85,39.6,-.476,0)
   glass(f,.12,w-.12,35.85,39.6,2,5,-.415,.015,1)
  elif w>2.5:
   for a,b in [(0,.4),(w-.42,w)]:s('Stone',a,b,35.85,39.6,-.48,0)
   glass(f,.4,w-.42,35.85,39.6,max(2,round(w/1.56)),5,-.43,.015,1)
  else:s('Stone',0,w,35.85,39.6,-.32,0)
  s('Stone',0,w,39.6,40.17,-.39,0)
  margin=.245 if k in (0,51) else .09 if k==5 else 0
  l,r=(0,w-margin) if k in (0,5) else (margin,w)
  if margin:
   a,b=(r,w) if k in (0,5) else (0,l)
   s('Stone',a,b,40.17,42.74,-.315,0)
  glass(f,l,r,40.17,42.74,max(1,round(w/1.32)),4,-.22,.068,1)
  s('Stone',0,w,42.74,h,-.35,0)
  return
 if k==9:
  # F009 end below triangular gable. P01 and 0930 show a return to the stair.
  # Wrap the outer post only. The rear and slot stay closed behind the recess.
  s('Stone',0,w,39.24,h,-.42,0)
  s('Stone',0,.428,35.81,39.25,-.382,0)
  s('Split',0,.428,32,35.81,-.382,0)
  s('Split',2.69,w,32,35.86,-.39,0)
  s('Stone',2.69,w,35.86,39.25,-.39,0)
  s('Recess',3.06,3.51,36.52,37.25,0,.023)
  for z in (36.59,36.72,36.84,37.05,37.12):
   s('Bead',3.12,3.45,z,z+.01,.023,.026)
  s('Silver',.045,.117,35.87,40.04,.008,.122)
  s('Cap',.42,2.69,39.18,39.24,-.4,.025)
  s('Hem',2.16,2.75,37.87,37.91,-.75,-.70)
  s('Light',2.1,2.21,37.71,38.04,-.79,-.66)
  s('Fold',2.02,2.30,38.04,38.076,-.86,-.59)
  return
 back(f,k,h)
def porch_end():
 # Open colonnade ahead of the setback wall under R12.
 f=Run([-8.26,-27.81],[-22.54,-27.81]);w=f.w
 plinth(f,0,w,35.85)
 for a in [0,4.76,9.52]:
  f.slab('Stone',a,a+.46,35.85,39.88,-.27,0)
  glass(f,a+.46,a+4.76,35.85,39.83,3,5,-.24,.067)
 plane(porch,lambda x,y:39.24,'Panel',True)
 g=Run(q[48],q[47])
 # 0933. Independent R12 arcade. No shared supports or wall cuts.
 stations=np.linspace(.26,g.w-.33,4)
 for x in stations:
  pier(g,x,39.36,35.88,.51,-.27)
  g.slab('Joint',x-.26,x+.26,35.578,35.592,-.57,.03)
  g.slab('Ashlar',x-.29,x+.29,39.06,39.246,-.56,.017)
 for x in stations[1:3]:
  g.slab('Hem',x-.11,x+.11,38.72,39.245,-.72,-.56)
  g.slab('Light',x-.099,x+.099,38.69,38.72,-.71,-.58)
 # Roof edge rail terminates on the porch, separate from the glazed span.
 for x in np.linspace(.41,g.w-.34,9):
  g.slab('Hem',x-.021,x+.021,40.16,41.152,-.232,-.181)
 for z in np.linspace(40.31,41.028,7):
  g.slab('Steel',.41,g.w-.34,z,z+.014,-.191,-.177)
 g.slab('Bead',.373,g.w-.31,41.14,41.193,-.241,-.17)

 # High court band spanning above the low hood. See crossbeam.csv and 0931.
 f=Run([15.70,-31.015],[2.5,-31.015])
 f.slab('Stone',0,f.w,39.39,40.085,-.902,0)
 f.slab('Cap',0,f.w,40.085,40.167,-.941,.034)
 f.slab('Panel',.01,f.w-.01,39.36,39.39,-.888,-.016)
 pier(f,10.66,39.4,35.88,.44,-.705)
 # Close the two slivers at the porch returns.
 for a,b in [([-8.26,-24.74],[-8.26,-27.81]),([-22.54,-27.81],[-22.54,-26.76])]:
  g=Run(a,b);g.slab('Stone',0,g.w,32,39.88,-.24,0)
def covers():
 # Folded metal deck and edge overhang. Keep the study cap clear of the lantern.
 for i,(poly,z) in enumerate(levels):
  if i not in (2,3,4):plane(poly,z,'Roof')
 def lid(poly,z,thick,rib):
  plane(poly,z,'Green')
  plane(poly,lambda x,y:z(x,y)-thick,'Fold',True)
  for pg in sh.get_parts(poly):
   for a,b in zip(orient(pg).exterior.coords,orient(pg).exterior.coords[1:]):
    f=Run(a,b)
    face('Fold',[[*a,z(*a)-thick],[*b,z(*b)-thick],[*b,z(*b)],[*a,z(*a)]])
    face('Rib',[[*a,z(*a)],[*b,z(*b)],[*b,z(*b)+.034],[*a,z(*a)+.034]])
  xl,yl,xr,yr=poly.bounds
  for y in np.arange(yl+.14,yr-.035,rib):
   p=box(xl,y,xr,y+.026)&poly
   if p.area<.0001:continue
   plane(p,lambda x,y:z(x,y)+.025,'Rib')
   for g in sh.get_parts(p):
    for a,b in zip(orient(g).exterior.coords,orient(g).exterior.coords[1:]):
     face('Green',[[*a,z(*a)],[*b,z(*b)],[*b,z(*b)+.025],[*a,z(*a)+.025]])
 lid(box(-23.52,-95.94,.21,-27.57)-box(-24,-72.74,-10.95,-62.98),hroof,.335,.61)
 lid(box(-24.71,-73.12,-10.59,-62.63),lambda x,y:51.773,.31,.67)
 lid(box(15.19,-36.63,24.83,-27.32),topst,.335,.52)
 # Southeast gable, a separate steeper ribbed pitch.
 pitch=lambda x,y:42.572-.68*(x-26.54)
 lid(box(26.54,-57.85,30.21,-37.25),pitch,.204,.393)
 ridge=Run([26.54,-37.25],[26.54,-57.85])
 ridge.slab('Stone',0,20.6,39.74,42.53,0,.37)
 ridge.slab('Fold',0,20.6,42.53,42.572,0,.40)
 for x,y in [(23.76,37.84),(21.93,57.27)]:
  Run([x,-y],[26.17,-y]).slab('Stone',0,26.17-x,39.75,42.565,-.19,.16)
 for y in [-37.38,-57.28]:
  f=Run([29.53,y],[26.54,y]) if y>-40 else Run([26.54,y],[29.53,y])
  wedge(f,0,f.w,39.748,pitch(*f.a)-.103,pitch(*(f.a+f.u*f.w))-.103,'Stone')
  pts=[(26.56,40.12),(28.98,40.12),(26.56,42)]
  face('GlassLow',[[x,y+(.013 if y>-40 else -.013),z] for x,z in (pts[::-1] if y>-40 else pts)])
  if y>-40:
   f.slab('Silver',.53,2.98,40.07,40.13,.014,.075)
   f.slab('Silver',2.927,2.99,40.13,42.045,.014,.075)
   # One diagonal extrusion follows the actual rake. Use the same vertical edge depth.
   a,b=.55,2.93
   points=[f.pt(x,d,h+(x-a)*.78) for d in [.014,.078] for x,h in [(a,40.11),(b,40.11),(b,40.177),(a,40.177)]]
   for order in [(4,5,6,7),(3,2,1,0),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
    face('Silver',[points[t] for t in order])
 # Ridge offset and localized housings fitted to the different measured roof bands.
 ax=Run([0,0],[1,0])
 def mass(a,b,y,t,h):
  ax.slab('Ashlar',a,b,39.735 if a>11.32 else 44.063,h-.07,y,t)
  ax.slab('Cap',a-.05,b+.05,h-.07,h,y-.05,t+.05)
 mass(.4,2.01,37.5,94.1,45.303);mass(2.91,5.08,108.7,114.42,45.09)
 for a,b,y,t,h in [(12.2,15,50.52,57.1,42.43),(17,25.55,45.95,49.1,43.31),(16.65,22.65,38.6,41.38,42.26)]:
  mass(a,b,y,t,h)
  g=Run([b,-y],[a,-y]);grille(g,.2,g.w-.2,h-1.14,h-.18)
 # Surveyed secondary bands. Do not assume a regular vent lattice over R01.
 for x,y,dx,dy,H in [(18.42,61.2,7.12,2.73,41.15),(18.45,64.75,1.21,3.74,41.22),
                     (19.7,67.72,1.12,1.89,41.19),(19.55,74.84,1,2.42,40.93),
                     (21.88,80.13,1.76,5.42,41.37),(22.07,54.15,4.73,2.17,42.425)]:
  mass(x-dx/2,x+dx/2,y-dy/2,y+dy/2,H)
 # Narrow R23 returns near the clerestory, independent of the ridge plane.
 ax.slab('Bead',-.075,.79,47.592,47.666,45.86,60.26)
 for t in np.arange(46.12,60.22,1.52):ax.slab('Fold',-.07,.66,47.49,47.60,t,t+.054)
def build():
 covers()
 for args in perimeters():side(*args)
 porch_end()
 stair_depth()
 partition()
 save({k:v for k,v in maps().items() if k in pool},'studies/carr-service.glb' if study else 'model.glb','STUDY_DIN' if study else 'RUL_DIN')
if __name__=='__main__':build()
