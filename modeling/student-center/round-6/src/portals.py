from entries import *
from mesh import face,colors,Run
colors.update(Anodized='dce1df',Gasket='222e34',Claret='761023',Soffit='961628',Reveal='54606a',Lens='fff2ce',Vision='33434b',Shadow='2c4049',Sill='a3aeac')
def tube(f,mat,start,end,r,steps=14):
 """Capped circular extrusion in the facade coordinate system."""
 a,b=np.array(start),np.array(end)
 axis=b-a;axis=axis/np.linalg.norm(axis)
 u=np.cross(axis,[1,0,0] if abs(axis[0])<.9 else [0,1,0])
 u/=np.linalg.norm(u)
 v=np.cross(u,axis) # left-handed wall basis
 ring=[r*(u*np.cos(t)+v*np.sin(t)) for t in np.linspace(0,2*np.pi,steps+1)]
 for p,q in zip(ring,ring[1:]):
  for loop in [[a+p,a+q,b+q,b+p],[a,a+q,a+p],[b,b+p,b+q]]:
   face(mat,[f.pt(*w) for w in loop])

def curtain(f):
 """Door leaf datum d=0. Separate fixed lites, projecting caps and transom grids."""
 s=f.slab;b=f.height;l,r=f.opening;street=f is D
 head=b+2.29
 top= b+2.80 if street else 43.19
 panel=.048 if street else .26
 # Integral metal threshold and support. No approach surface.
 s('Base',l,r,34,b-.025,-.12,.062)
 s('Sill',l,r,b-.025,b,-.12,.079)
 for a,c in f.pairs:
  mid=(a+c)/2
  for j,k in [(a,mid),(mid,c)]:
   s('Shadow',j,k,b+.012,head,-.033,0)
   for lo,hi in [(j,j+.079),(k-.079,k)]:
    s('Anodized',lo,hi,b+.006,head,-.014,.064)
   for low,high in [(0,.224),(.522,.559),(1.707,1.75),(2.14,2.29)]:
    s('Anodized',j+.079,k-.079,b+low,b+high,-.003,.062)
   for edge in [j+.09,k-.09]:
    s('Gasket',edge-.011,edge+.011,b+.224,head-.15,-.002,.014)
   xx=mid+(-.119 if j==a else .119)
   for h in [.798,1.058]:
    tube(f,'Frame',(xx,0,b+h),(xx,.147,b+h),.018)
   tube(f,'Anodized',(xx,.147,b+.78),(xx,.147,b+1.08),.021)
   for h in [.31,1.24,1.98]:
    tube(f,'Frame',(a+.015 if j==a else c-.015,.071,b+h),(a+.015 if j==a else c-.015,.071,b+h+.096),.013)
   # Rebate, glazing beads, handle roses and separated hinge barrels
   for low,high in [(.224,.522),(.559,1.707),(1.75,2.14)]:
    for z in [b+low,b+high]:
     s('Gasket',j+.079,k-.079,z-.013,z+.013,.001,.023)
    for edge in [j+.083,k-.083]:
     s('Bead',edge-.007,edge+.007,b+low,b+high,.023,.047)
   for h in [.798,1.058]:
    tube(f,'Bead',(xx,.003,b+h),(xx,.033,b+h),.042)
   # Continuous brush under the leaf
   s('Hem',j+.006,k-.006,b+.001,b+.022,-.023,.025)
  s('Gasket',mid-.006,mid+.006,b+.006,head,.064,.067)
  # deep reveals behind outer sidelights
  for edge in (a,c):
   s('Gasket',edge-.029,edge+.029,b,head,-.06,panel+.066)
   s('Anodized',edge-.024,edge+.024,b,head,panel+.066,panel+.091)
  s('Anodized',a,c,head,head+.084,-.05,panel+.084)
  s('Gasket',a+.03,c-.03,head-.012,head+.003,.065,panel+.062)
  for side in (a,c):
   s('Frame',side-.034,side+.034,b+.01,head-.001,.065,panel+.064)
 cuts=[l]+[p for pair in f.pairs for p in pair]+[r]
 for j,(a,c) in enumerate(zip(cuts,cuts[1:])):
  if j%2 or c-a<.001:continue
  s('Vision',a,c,b,head,panel-.044,panel)
  for y in ([.065,1.22] if street else [.06,.59,1.16,1.73]):
   s('Frame',a,c,b+y-.032,b+y+.032,panel,panel+.078)
  s('Anodized',a,c,head,head+.083,panel-.04,panel+.08)
 for a in [l,r]:
  s('Anodized',a-.032,a+.032,b,top,-.04,panel+.093)
 ticks=[l,*f.pairs[0],r] if street else np.linspace(l,r,6)
 for j,(a,c) in enumerate(zip(ticks,ticks[1:])):
  s('GlassTransom' if j%2 else 'GlassReturn',a,c,head+.083,top,panel-.046,panel)
 for x in ticks:
  s('Gasket',x-.022,x+.022,head+.083,top,panel-.02,panel+.017)
  s('Frame',x-.012,x+.012,head+.083,top,panel+.017,panel+.052)
 for z in np.linspace(head+.083,top,2 if street else 10)[1:]:
  s('Gasket',l,r,z-.038,z+.038,panel-.008,panel+.048)
  s('Frame',l-.018,r+.018,z-.022,z+.022,panel+.048,panel+(.10 if street else .32))
  if not street:
   s('Anodized',l-.018,r+.018,z-.027,z+.027,panel+.32,panel+.336)
   for x in ticks:s('Reveal',x-.015,x+.015,z-.065,z-.022,panel+.049,panel+.309)
 if not street:
  s('Cap',l-.04,r+.04,top+.04,44.49,-.02,panel+.095)
  for x in np.linspace(l,r,5):s('Frame',x-.011,x+.011,top+.04,44.49,panel+.095,panel+.112)

def canopy(sign):
 f=S;s=f.slab;b=S.height
 l,r=canopy_left,inside
 lip=canopy_end
 slope=.218
 flat=b+2.805
 raised=b+2.941
 intercept=raised-slope*joint
 # Rising sheet and a level fascia closure, with independent top survey fit.
 bend=joint+.58/.209
 for start,end,z0,z1 in [(joint,bend,40.24,40.82),(bend,lip,40.82,40.82)]:
  pts=[f.pt(x,d,h) for d,h in [(start,intercept+slope*start),(end,intercept+slope*end),(end,z1),(start,z0)] for x in (l,r)]
  for ids in [[0,1,3,2],[4,5,7,6],[0,2,4,6],[1,7,5,3]]:
   face('Soffit' if ids[1]==1 else 'Red',[pts[i] for i in ids])
 s('Claret',l,r,flat+.015,40.24,-recess+.12,joint)
 s('Red',l,r,flat-.016,raised+.035,joint-.056,joint+.014)
 s('Claret',l,r,40.26,40.83,lip-.008,lip+.012)
 for a,c in zip(np.linspace(l,r,6),np.linspace(l,r,6)[1:]):
  s('Red',a+.006,c-.006,40.275,40.717,lip+.012,lip+.044)
 s('Red',l-.014,r+.014,40.728,40.858,lip-.042,lip+.061)
 s('Claret',l-.018,r+.018,40.254,40.28,lip-.074,lip+.056)
 sign(f,l+.28,r-.35,40.308,.374,lip+.051)
 # Three trays, folded edges, standing joints and trim rings. No emitted light.
 for a,c in zip(np.linspace(l,r,4),np.linspace(l,r,4)[1:]):
  s('Soffit',a+.006,c-.006,intercept-.004,intercept+.011,joint,lip-.022,slope)
  s('Soffit',a+.006,c-.006,flat,flat+.022,-recess+.125,joint-.055)
 for x in np.linspace(l,r,4):
  s('Claret',x-.007,x+.007,intercept-.017,intercept+.008,joint,lip-.021,slope)
  s('Claret',x-.007,x+.007,flat-.009,flat+.017,-recess+.125,joint-.05)
 for j in np.linspace(joint+.18,lip-.13,23):
  s('Claret',l,r,intercept-.008,intercept-.003,j,j+.006,slope)
 for j in np.arange(-recess+.28,joint-.1,.16):
  s('Claret',l,r,flat-.003,flat+.003,j,j+.004)
 for x in np.linspace(l+1.04,r-.97,4):
  d=joint-1.19
  for mat,lo,hi,rad in [('Frame',-.017,.009,.104),('Gasket',-.019,-.016,.089),('Lens',-.021,-.018,.072)]:
   tube(f,mat,(x,d,flat+lo),(x,d,flat+hi),rad,24)
 # Rectangular wall fitting and small red faceplate from daylight photograph.
 D.slab('Dark',-4.27,-3.71,39.05,39.215,.149,.25)
 D.slab('Lens',-4.205,-3.775,39.09,39.175,.25,.255)
 D.slab('Claret',-4.52,-4.39,b+1.99,b+2.135,.159,.203)
 D.slab('Bead',-4.503,-4.407,b+2.03,b+2.07,.203,.208)
 # Right wall, split-face bottom courses and stepped band joints.
 rear=-recess+.15
 s('Base',inside-.04,outside,34,b-.07,rear,wall_end)
 s('Split',inside-.044,outside,b-.07,b+.533,rear,wall_end)
 s('Cap',inside-.057,outside+.009,b+.533,b+.575,rear,wall_end+.012)
 s('Stone',inside,outside-.012,b+.575,41.59,rear,wall_end-.012)
 for z in [b+1.2,b+2.4,b+3.6]:
  s('Joint',inside-.008,outside-.005,z-.012,z+.012,rear,wall_end-.006)
  s('Stone',inside-.017,inside+.025,z+.012,z+.037,rear,wall_end-.004)
 s('Cap',inside-.019,outside+.019,41.59,41.66,rear-.015,wall_end+.026)
 # Bracket and saucer from Rutgers 4.jpg. Scan has texture but weak lamp geometry.
 d=5.55
 for mat,x0,x1,z,rad in [('Dark',-.062,.006,40.2,.112),('Dark',-.45,0,40.2,.023),('Bead',-.45,0,40.26,.012)]:
  tube(f,mat,(inside+x0,d,z),(inside+x1,d,z),rad)
 for mat,z0,z1,rad in [('Dark',40.14,40.38,.061),('Lens',40.38,40.59,.079),('Frame',40.59,40.615,.265),('Dark',40.615,40.66,.074)]:
  tube(f,mat,(inside-.45,d,z0),(inside-.45,d,z1),rad,28)
 for z in [40.255,40.308,40.358]:
  tube(f,'Dark',(inside-.45,d,z),(inside-.45,d,z+.025),.074,20)
 # Standalone columns. The head projects slightly beyond the shafts.
 for a,c in piers:
  s('Base',a-.032,c+.032,34,b-.07,back-.032,back+.452)
  s('Split',a-.032,c+.032,b-.07,b+.57,back-.032,back+.452)
  s('Cap',a-.035,c+.035,b+.57,b+.606,back-.035,back+.455)
  s('Stone',a,c,b+.606,40.41,back,back+.42)
  for z in [b+1.20,b+2.40,b+3.6]:
   s('Joint',a-.005,c+.005,z-.009,z+.009,back-.005,back+.425)
   s('Stone',a-.013,c+.013,z+.009,z+.035,back-.013,back+.433)
 s('Stone',-9.80,l+.025,40.396,41.58,back-.036,back+.464)
 s('Cap',-9.828,l+.05,41.58,41.65,back-.078,back+.51)
 # High strip seen in the overhead returns continues above the transverse fold.
 s('Stone',l+.025,r,40.235,41.58,back-.036,back+.464)
 s('Cap',l+.05,r,41.58,41.65,back-.078,back+.51)
 # Fixed masonry only. Master supplies separate benches on the street side.
 seat_end=piers[0][0]-.032
 s('Base',seat_start,seat_end,34,b-.16,back,back+.42)
 s('Split',seat_start,seat_end,b-.16,b+.642,back,back+.42)
 s('Stone',seat_start-.015,seat_end,b+.642,b+.735,back-.029,back+.449)
 for x in np.arange(seat_end-1.21,seat_start,-1.21):
  s('Joint',x-.004,x+.004,b+.732,b+.737,back-.03,back+.45)


def return_lights(f,b,w,top=43.19):
 # wrap the glazed court corner onto the short angled return
 s=f.slab
 s('Vision',0,w,b,top,-.13,.005)
 for x in [0,w]:
  s('Frame',x-.032,x+.032,b,top,-.155,.082)
 for z in np.linspace(b+2.373,top,10).tolist()+[b+.07,b+.59,b+1.16,b+1.73]:
  s('Frame',0,w,z-.023,z+.023,0,.25)
 s('Cap',0,w,top+.024,44.49,-.14,.095)

def screen(f,l,r,b,t):
 """Open slatted shades on the flanking tall glazed bays."""
 s=f.slab
 for z in np.linspace(b,t,8)[1:-1]:
  s('Bead',l-.05,r+.05,z-.034,z+.025,.841,.876)
  for edge in (l,r):
   s('Frame',edge-.025,edge+.025,z-.073,z+.029,-.12,.87)
  for x in np.linspace(l+.12,r-.12,6):
   s('Reveal',x-.023,x+.023,z-.12,z-.019,-.13,.77)
  for d in np.linspace(.14,.77,6):
   s('Frame',l,r,z-.022,z+.023,d,d+.072,.018)
   s('Hem',l,r,z-.024,z-.012,d+.067,d+.075,.018)
