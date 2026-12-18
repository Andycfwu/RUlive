from controls import *
colors.update(Aluminum='d6d8d6',Frame='b9c1c2',Hem='707e80',Recess='4f4e49',Gasket='272e32',Vision='37464a',GlassLow='273941',GlassWarm='4c504d',GlassCool='42545d',GlassBlue='354857',Light='f8f0d7',Sill='abb1b3',Reveal='827b70',Green='37685f',Rib='518075',Panel='dfddd3',Steel='929797',Drip='bcbab0',Spandrel='4a4942',Sign='233d55',Stone='cdb79d',Ashlar='c2af98',Base='9c9281',Split='a7a097')
def band(f,a,b,z):
 s=f.slab
 s('Joint',a,b,z,z+.011,-.02,.008)
 s('Ashlar',a,b,z+.011,z+.036,-.02,.024)
def cap(f,a,b,z):
 s=f.slab
 s('Stone',a,b,z-.015,z+.21,-.345,0)
 s('Cap',a-.02,b+.02,z+.21,z+.295,-.368,.06)
 s('Hem',a-.021,b+.021,z+.291,z+.321,-.37,.064)
def glass(f,a,b,z,t,n=4,r=5,d=-.24,depth=.04,shade=0,slant=0,stair=False):
 # A single exterior pane with separate pressure plates, gaskets and horizontal rails.
 s=f.slab
 mats=[['GlassLow','Glass','GlassReturn','GlassLow'],['GlassWarm','GlassCool','Vision','GlassWarm'],['GlassBlue','GlassCool','GlassBlue','GlassReturn']][shade]
 xs=np.linspace(a,b,n+1)
 roof=lambda x:t+slant*(x-a)
 lo=min(t,roof(b))
 for j,(l,u) in enumerate(zip(xs,xs[1:])):
  if stair:
   # Single translucent front below the screen. Upper lights keep an opaque tint.
   cut=43.31
   face('StairGlass',[f.pt(v,d,y) for v,y in [(l,z),(u,z),(u,cut),(l,cut)]])
   wedge(f,l,u,cut,roof(l),roof(u),mats[j%4],d-.046,d)
  else:wedge(f,l,u,z,roof(l),roof(u),mats[j%4],d-.046,d)
 for x in xs:
  s('Gasket',x-.031,x+.031,z-.015,roof(x),d-.02,d+.019)
  s('Hem',x-.021,x+.021,z-.017,roof(x),d+.019,d+.071)
 for x in [a,b]:
  s('Reveal',x-.042,x+.042,z-.041,roof(x),d-.04,.005)
  s('Bead',x-.031,x+.031,z-.04,roof(x),0,.025)
 def rail(y,tip):
  s('Gasket',a,b,y-.041,y+.039,d-.007,d+.023)
  s('Hem',a,b,y-.021,y+.016,d+.021,tip)
  s('Frame',a-.014,b+.014,y-.033,y+.028,tip,tip+.026)
 for j,y in enumerate(np.linspace(z,lo,r+1)):
  rail(y,.012 if j==0 else depth)
 if slant:
  step=(lo-z)/r
  for y in np.arange(lo+step,max(t,roof(b))-.08,step):
   x=a+(y-t)/slant;l,u=(x,b) if slant>0 else (a,x)
   s('Frame',l,u,y-.026,y+.026,d-.01,depth+.025)
 else:s('Reveal',a,b,t+.018,t+.048,d-.08,.016)
 s('Sill',a-.035,b+.035,z-.088,z-.036,d-.065,.076)
 s('Hem',a-.035,b+.035,z-.095,z-.071,.052,.085)
def light(f,x,z,d=0):
 s=f.slab
 s('Hem',x-.18,x+.18,z-.08,z+1.05,d,d+.085)
 s('Aluminum',x-.152,x+.152,z-.033,z+1.01,d+.077,d+.19)
 s('Light',x-.125,x+.125,z,z+.981,d+.19,d+.25)
 for dx in (-.129,0,.129):s('Bead',x+dx-.009,x+dx+.009,z,z+.98,d+.244,d+.268)
 for y in [z,z+.967]:s('Frame',x-.16,x+.16,y-.025,y+.025,d+.08,d+.267)
def pier(f,x,h,b=35.91,w=.55,depth=0):
 s=f.slab;a=x-w/2;r=x+w/2
 s('Split',a-.04,r+.04,32,b,depth-w/2-.04,depth+w/2+.04)
 s('Cap',a-.047,r+.047,b,b+.058,depth-w/2-.044,depth+w/2+.044)
 s('Stone',a,r,b+.058,h,depth-w/2,depth+w/2)
 for y in np.arange(b+.76,h-.09,.84):
  s('Base',a-.01,r+.01,y,y+.021,depth-w/2-.01,depth+w/2+.01)
def grille(f,l,r,z,t,d=.01):
 s=f.slab;s('Recess',l,r,z,t,d-.12,d)
 for y in np.arange(z+.033,t-.01,.096):s('Bead',l,r,y-.016,y+.015,d,d+.074)
 for x in np.linspace(l,r,max(2,int((r-l)/1.18)+1)):s('Frame',x-.023,x+.023,z,t,d,d+.095)
 for y in (z,t):s('Hem',l,r,y-.04,y+.04,d-.025,d+.10)
def plinth(f,a,b,z=35.95):
 s=f.slab
 s('Split',a,b,32,z-.06,-.32,.019)
 s('Cap',a,b,z-.06,z,-.34,.051)
def inset(f,a,b,z,t,n,r,d=-.26,sh=0):
 glass(f,a,b,z,t,n,r,d,.033,sh)
from entries import *
colors.update(CanopyLetters='fafbff',Channel='aeb7be',Lantern='fff2c9',CopperRed='a31928',Seam='891622')
def dining_light(f,x,z,d):
 s=f.slab
 s('Hem',x-.19,x+.19,z-.08,z+1.113,d,d+.09)
 s('Lantern',x-.151,x+.151,z,z+1.035,d+.09,d+.257)
 for k in [-.161,0,.161]:
  s('Silver',x+k-.012,x+k+.012,z-.046,z+1.084,d+.255,d+.286)
 for h in [-.028,.055,.968,1.046]:
  s('Bead',x-.18,x+.18,z+h,z+h+.022,d+.064,d+.282)
 for k in [-.17,.153]:
  s('Frame',x+k,x+k+.017,z-.03,z+1.067,d+.084,d+.258)
def portal(key):
 f=doors[key];s=f.slab;club=key=='Club'
 dep=.31 if club else .35
 l,r=bank(f,key);w=f.w
 for a,b in [(0,l),(r,w)]:
  s('Split',a,b,32,35.96,-.13,dep)
  s('Stone',a,b,35.96,39.63,-.155,dep)
 for x in [l-.21,r+.21]:(light if club else dining_light)(f,x,37.6 if club else 37.65,dep)
 s('Stone',l,r,f.h+3.14,39.62,-.185,dep)
 # Red sloped sheet, folded edge, underside and soffit lights.
 a,b,d,t,sl=(-.83,w+.83,5.49,38.85,.115) if club else (-.78,w+.54,6.68,38.83,.133)
 # LiDAR returns over the back of both hoods are nearly flat before the upturn.
 bend=1.79 if club else 2.71
 sl=(t+sl*d-t)/(d-bend)
 peak=t+sl*(d-bend)
 for m,dx,h0,h1 in [('Soffit',0,-.31,-.16),('Red',0,-.16,0),('Claret' if club else 'CopperRed',0,-.355,-.31)]:
  s(m,a,b,t+h0,t+h1,dep-.04,bend)
  s(m,a,b,t+h0-sl*bend,t+h1-sl*bend,bend,d,sl)
 t-=sl*bend
 s('Red',a-.025,b+.025,t+sl*d-.49,t+sl*d+.045,d-.09,d+.053)
 s('Hem',a-.032,b+.031,t+sl*d+.041,t+sl*d+.078,d-.093,d+.064)
 for i in [a,b]:
  s('Red',i-.032,i+.032,t+sl*bend-.425,t+sl*bend+.052,dep-.05,bend)
  s('Hem',i-.046,i+.046,t+sl*bend+.044,t+sl*bend+.072,dep,bend)
  s('Red',i-.032,i+.032,t-.425,t+.052,bend,d,sl)
  s('Hem',i-.046,i+.046,t+.045,t+.072,bend,d,sl)
 for x in np.arange(a+1.21,b-.065,1.21):s('Claret',x-.009,x+.009,t+sl*d-.476,t+sl*d+.039,d+.05,d+.063)
 if not club:
  # Shallow transverse joints on the red pan and a folded lower return.
  s('Claret',a,b,peak-.516,peak-.49,d-.18,d+.05)
  s('CopperRed',a+.04,b-.04,peak-.49,peak-.34,d-.18,d-.09)
  for o in np.r_[np.linspace(dep+.18,bend,10),np.linspace(bend,d-.11,17)[1:]]:
   theta=sl if o>bend else 0
   level=t if theta else t+sl*bend
   s('Seam',a+.033,b-.033,level-.359,level-.354,o-.004,o+.004,theta)
  sign(f,a+.15,b-.15,peak-.415,.394,d+.062,'LIVINGSTON DINING COMMONS',lit=True)
 for x in ([l+.35,r-.35] if club else []):
  for o in [d*.36,d*.74]:
   theta=sl if o>bend else 0
   level=t if theta else t+sl*bend
   s('Bead',x-.126,x+.126,level-.39,level-.348,o-.12,o+.12,theta)
   s('Light',x-.087,x+.087,level-.395,level-.386,o-.084,o+.084,theta)
 if club:sign(f,a+.66,b-.66,t+sl*d-.39,.341,d+.071,'THE RUTGERS CLUB')
 # Upper ribbon and the projecting clerestory above the Club.
 from copy import copy
 g=copy(f);g.a+=dep*f.v
 g.slab('Stone',0,w,39.58,40.17,-.28,0)
 glass(g,0,w,40.17,42.74,5 if club else 3,4,-.205,.063,1)
 if not club:
  # Narrow pairs of uprights bracket the center bay over the entrance.
  for x in [w/3-.15,2*w/3+.15]:
   g.slab('Gasket',x-.029,x+.029,40.17,42.74,-.205,-.139)
   g.slab('Hem',x-.017,x+.017,40.17,42.74,-.139,-.115)
 g.slab('Stone',0,w,42.74,44.08,-.28,0)
 if club:
  g.slab('Ashlar',0,w,44.08,44.48,-.29,0)
  glass(g,0,w,44.49,51.39,5,6,-.185,.089,2)
  g.slab('Fold',0,w,51.39,51.773,-.37,0)
