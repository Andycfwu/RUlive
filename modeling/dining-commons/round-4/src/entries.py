"""Exterior profiles on the retained sill stations. No assumed operation."""
from controls import *
colors.update(Transom='90b1bf',Backing='8c8272',Glazing='7f9ba4',ReturnGlass='68808a',SmokeGlass='64777b',UpperGlass='708894',
              Silver='c4ced1',EdgeLight='e0e5e4',Extrusion='8a9ba0',Rubber='29343a',
              Flight='403c35',Landing='b0a89a',StairRail='554f48',Well='aa9d8a',
              StairGlass='526e78',HeadShadow='424746',SpanGlass='556e7c')
def lite(f,m,l,r,b,t,d):
 # One plane at the back of the daylight opening.
 face(m,[f.pt(x,d,z) for x,z in [(l,b),(r,b),(r,t),(l,t)]])
def bank(f,key):
 s=f.slab;z=f.h;x=f.center;w=f.span;a=x-w/2;b=x+w/2
 club=key=='Club';carr=key in ('Carr','Avenue')
 pad=.85 if key=='Dining' else 0
 l=a-pad;u=b+pad
 s('Base',l,u,32,z-.024,-.15,.045)
 s('Sill',l,u,z-.024,z,-.14,.084)
 s('Extrusion',l,u,z-.022,z-.003,.084,.105)
 for d in (.028,.047,.065):s('EdgeLight',l+.04,u-.04,z,z+.003,d,d+.006)
 # The Club walk shows a deeper right header terminating on the center mullion.
 def stile(v,lo,hi,half,depth):
  s('Rubber',v-half-.012,v+half+.012,z+lo,z+hi,-.119,-.012)
  s('Extrusion',v-half,v+half,z+lo,z+hi,-.012,depth-.013)
  s('Silver',v-half+.002,v+half-.002,z+lo,z+hi,depth-.013,depth)
  for t in [v-half+.003,v+half-.006]:
   s('EdgeLight',t,t+.004,z+lo,z+hi,depth,depth+.004)
 def rail(l,r,lo,hi,d):
  s('Rubber',l,r,z+lo-.009,z+hi+.009,-.112,-.016)
  s('Extrusion',l,r,z+lo,z+hi,-.016,d-.012)
  s('Silver',l,r,z+lo+.003,z+hi-.003,d-.012,d)
  s('EdgeLight',l,r,z+hi-.006,z+hi,d,d+.006)
 for v in sorted(set([a,b,l,u]+([x] if club else []))):
  stile(v,.003,3.055,.048,.115)
  s('Extrusion',v-.051,v+.051,z+.004,z+.06,.114,.127)
 # Vertical and horizontal rubber seals continue around each recessed pane.
 pieces=2 if carr else 8 if club else 4
 # 0972 left fixed pane with a delicate flush joint and four horizontal bars.
 if club:
  lite(f,'ReturnGlass',a,x,z+.011,z+2.37,-.072)
  rail(a+.048,x-.048,.015,.072,.069)
  for y in (.44,.91,1.39,1.86):rail(a+.048,x-.048,y,y+.037,.069)
  s('Rubber',a+w*.25-.006,a+w*.25+.006,z+.08,z+2.35,-.072,-.062)
 for i in range(4 if club else 0,pieces):
  v=a+i*w/pieces;t=v+w/pieces
  if i and not (club and i==4):stile(v,.007,2.35,.031,.087 if i%2 else .106)
  dlo=.048 if v==a or club and i==4 else .031
  dhi=.048 if i+1==pieces or club and i==3 else .031
  deep=-.072 if (i%4 in (0,3)) else -.044
  lite(f,'ReturnGlass' if club and i<4 else 'Glazing',v,t,z+.01,z+2.37,deep)
  for lo,hi in [(.013,.153),(.947,1.042),(2.257,2.355)]:
   rail(v+dlo,t-dhi,lo,hi,.052 if deep<-.05 else .08)
 # Transom and jamb profiles. No fake pull hardware or poster textures.
 for left,right in ([(a,x),(x,b)] if club else [(a,b)]):
  active=not club or left==x
  h=2.595 if active else 2.39
  rail(left+.048,right-.048,2.354,h,.154 if active else .081)
  if key=='Dining':
   lite(f,'Transom',left,right,z+h,z+3.08,-.079)
   # Shallow backing and the inner reveal visible through the clear transom.
   s('Backing',left,right,z+h,z+3.1,-.57,-.54)
   for u1 in (left,right-.04):
    s('Silver',u1,u1+.04,z+h,z+3.1,-.54,-.104)
   for z1 in (z+h,z+3.055):
    s('Extrusion',left,right,z1,z1+.025,-.54,-.103)
   s('Hem',x-.023,x+.023,z+h,z+3.06,-.535,-.467)
  else:lite(f,'UpperGlass',left,right,z+h,z+3.08,-.079)
  if active:
   c=(left+right)/2
   s('Gasket',c-.13,c+.13,z+2.426,z+2.486,.154,.176)
   s('Rubber',left+.052,right-.052,z+2.375,z+2.386,.154,.16)
 for p,q0 in [(l,a),(b,u)]:
  if q0<=p:continue
  lite(f,'SmokeGlass',p,q0,z+.009,z+3.06,-.094)
  for y in (.015,.66,1.29,1.92,2.54):rail(p+.048,q0-.048,y,y+.062,.064)
 if key=='Dining':
  # 0931. Clear vision strip over a sliding head. Preserve all four lower lights.
  s('Silver',a+.055,b-.055,z+2.518,z+2.56,.154,.185)
  s('Hem',a+.066,b-.066,z+2.506,z+2.518,.156,.18)
  for u0 in [a+.085,b-.157]:
   s('EdgeLight',u0,u0+.072,z+2.397,z+2.554,.16,.19)
  for d0 in [.006,.079]:
   s('Sill',a+.06,b-.06,z+.003,z+.009,d0,d0+.008)
  for k in [l+.048,u-.06]:
   s('EdgeLight',k,k+.012,z+.015,z+3.05,.063,.081)
 elif carr:stile(x,2.60,3.05,.025,.07)
 rail(l,u,3.055,3.147,.137)
 s('HeadShadow',l,u,z+3.147,z+3.158,-.085,.135)
 return l,u

def stair_depth():
 # P01 records the diagonal and return through the lower two lights. An unstepped
 # outline avoids implying tread count, circulation beyond the visible turn or use.
 ax=Run([0,0],[1,0]);s=ax.slab
 s('Well',15.86,23.022,36.39,44.24,35.81,35.89)
 Run([16.137,-36],[16.137,-28.09]).slab('Well',0,7.91,36.39,44.31,-.08,0)
 s('Well',15.86,22.98,36.49,36.65,28.12,35.9)
 s('Well',16,22.98,43.55,43.65,28.12,35.85)
 def flight(a,b,z,t):
  g=Run(a,b);w=g.w
  def bar(l,r,h1,h2,thick,inside,outside,m):
   def xyz(x,y,k):return g.pt(x,y,h1+(h2-h1)*x/w+k)
   pts=[xyz(x,y,k) for k in (-thick,0) for x,y in [(l,outside),(r,outside),(r,inside),(l,inside)]]
   for ids in [(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7),(3,2,1,0)]:face(m,[pts[i] for i in ids])
  bar(0,w,z,t,.241,-.62,.62,'Flight')
  for h in [.52,.97]:bar(0,w,z+h,t+h,.038,.557,.60,'StairRail')
  for v in np.linspace(.04,w-.04,4):
   h=z+(t-z)*v/w
   g.slab('StairRail',v-.018,v+.018,h-.04,h+.97,.553,.598)
 # Stop the silhouette at the opaque base instead of extending through site grade.
 flight([21.73,-32.882],[21.73,-30.04],36.41,37.88)
 s('Landing',20.8,22.35,37.639,37.88,28.51,30.04)
 flight([20.8,-29.13],[16.12,-29.13],37.88,40.23)
 for h in [38.4,38.85]:
  s('StairRail',20.8,22.33,h-.039,h,28.53,28.57)
  s('StairRail',22.29,22.33,h-.039,h,28.57,30.04)
 s('StairRail',22.29,22.33,37.88,38.85,28.53,28.57)
