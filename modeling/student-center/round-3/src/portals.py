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
 s=f.slab;b=f.height;l,r=f.opening;street=f is S
 head=b+2.29
 top= b+2.64 if street else 43.19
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
  for y in ([.065,1.11] if street else [.06,.59,1.16,1.73]):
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
 # Flat rear soffit and upturned standing-seam front measured from overhead returns
 joint=1.66
 s('Claret',l,r,39.40,40.23,.13,joint)
 # One tapered shell. The joint at the front of the flat soffit is lower than the lip.
 lip=canopy_end
 bottom=.218
 intercept=39.563-bottom*joint
 p=[f.pt(x,d,z) for y,z in [(joint,39.563),(lip,40.278),(lip,40.82),(joint,40.23)] for x,d in [(l,y),(r,y)]]
 for ids,mat in [([0,1,3,2],'Soffit'),([2,3,5,4],'Red'),([4,5,7,6],'Red'),([6,7,1,0],'Red'),([0,2,4,6],'Red'),([1,7,5,3],'Red')]:
  face(mat,[p[i] for i in ids])
 s('Claret',l,r,40.26,40.83,lip,lip+.012)
 for a,c in zip(np.linspace(l,r,6),np.linspace(l,r,6)[1:]):
  s('Red',a+.006,c-.006,40.275,40.717,lip+.012,lip+.044)
 s('Red',l-.014,r+.014,40.728,40.858,lip-.042,lip+.061)
 s('Claret',l-.018,r+.018,40.254,40.28,lip-.074,lip+.056)
 sign(f,l+.28,r-.55,40.308,.374,lip+.051)
 s('Red',l,r,39.388,39.59,joint-.05,joint+.01)
 for a,c in zip(np.linspace(l,r,4),np.linspace(l,r,4)[1:]):
  s('Soffit',a+.008,c-.008,intercept-.018,intercept+.003,joint,lip-.025,bottom)
  s('Soffit',a+.008,c-.008,39.377,39.41,.15,joint-.05)
 for x in np.linspace(l,r,4):
  s('Claret',x-.008,x+.008,intercept-.033,intercept+.014,joint,lip-.021,bottom)
 for j in np.linspace(joint+.18,lip-.13,23):
  s('Claret',l,r,intercept-.022,intercept-.016,j,j+.007,bottom)
 for x in np.linspace(l+1.32,r-1.1,4):
  tube(f,'Frame',(x,1.17,39.349),(x,1.17,39.386),.108,24)
  tube(f,'Lens',(x,1.17,39.344),(x,1.17,39.352),.074,24)
 s('Dark',-4.27,-3.71,38.95,39.115,.149,.25)
 s('Lens',-4.205,-3.775,38.99,39.075,.25,.255)
 # End wall and plinth. Continue below low-side grade.
 s('Base',inside,outside,34,b+.54,.158,wall_end)
 s('Stone',inside+.012,outside-.012,b+.54,41.59,.159,wall_end-.012)
 for z in [37.8,39.0,40.8]:
  s('Joint',inside+.009,outside-.009,z-.006,z+.006,.165,wall_end-.008)
 s('Cap',inside-.019,outside+.019,41.59,41.66,.14,wall_end+.026)
 # Photo-supported facade lamp, unlit
 tube(f,'Dark',(inside-.069,5.25,40.2),(inside+.013,5.25,40.2),.112)
 s('Dark',inside-.10,inside+.02,40.05,40.34,5.18,5.33)
 tube(f,'Dark',(inside-.36,5.25,40.2),(inside,5.25,40.2),.027)
 tube(f,'Dark',(inside-.36,5.25,40.18),(inside-.36,5.25,40.38),.055)
 tube(f,'Lens',(inside-.36,5.25,40.38),(inside-.36,5.25,40.57),.082)
 tube(f,'Frame',(inside-.36,5.25,40.57),(inside-.36,5.25,40.60),.267,28)
 for z in [40.255,40.308,40.358]:
  tube(f,'Dark',(inside-.36,5.25,z),(inside-.36,5.25,z+.025),.074,20)
 tube(f,'Dark',(inside-.36,5.25,40.60),(inside-.36,5.25,40.655),.074,20)
 # Framed pier and raised lintel left of the recessed door group
 for a in [-9.78,-6.67]:
  s('Base',a-.025,a+.415,34,b+.55,.155,1.69)
  s('Stone',a,a+.39,b+.55,41.56,.16,1.67)
 s('Stone',-9.78,l+.02,40.34,41.54,.155,1.68)
 s('Cap',-9.81,l+.03,41.54,41.61,.155,1.705)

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
