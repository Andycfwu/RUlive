from portals import *
from finish import *

def glass(f,l,r,b,t,n,rows,depth=-.185,fin=.115,style='neutral'):
 """Single sealed plane per bay. Stops, caps, flanges and drip are physical."""
 s=f.slab
 a=np.linspace(l,r,n+1)
 for i,(left,right) in enumerate(zip(a,a[1:])):
  mat=dict(street=['GlassLow','Glass','GlassReturn','GlassLow'],court=['GlassOlive','GlassShade','GlassShade','GlassOlive'],
           side=['GlassLow','GlassReed','GlassReturn'],tower=['GlassLow','GlassTransom','Glass'],
           neutral=['Glass','GlassReed','GlassReturn'])[style]
  s(mat[i%len(mat)],left,right,b,t,depth-.045,depth)
 for x in a:
  s('Gasket',x-.034,x+.034,b,t,depth-.014,depth+.02)
  s('Hem',x-.022,x+.022,b,t,depth+.019,depth+.083)
  s('Bead',x-.014,x+.014,b,t,depth+.083,depth+.09)
 for x in (l,r):
  s('Frame',x-.032,x+.032,b,t,depth+.09,.022)
  s('Reveal',x-.037,x+.037,b,t,.022,.036)
 for i,z in enumerate(np.linspace(b,t,rows+1)):
  end=i in [0,rows];tip=.04 if end else fin
  s('Gasket',l,r,z-.044,z+.044,depth-.01,depth+.024)
  s('Hem',l,r,z-.031,z+.031,depth+.024,depth+.10)
  s('Frame',l,r,z-.015,z+.015,depth+.1,tip)
  s('Frame',l-.02,r+.02,z-.028,z+.028,tip,tip+.023)
  if not end and fin>.15:
   for x in a:
    s('Hem',x-.016,x+.016,z-.072,z-.015,depth+.075,tip-.045)
 s('Sill',l-.032,r+.032,b-.074,b-.036,-.14,.085)
 s('Hem',l-.032,r+.032,b-.089,b-.05,.079,.09)
 s('Reveal',l,r,t+.03,t+.054,depth,.01)
def facade(f,x,y,b,h):
 w=f.w;s=f.slab
 mat='Stone'
 holes=[]
 def opening(l,r,z,t,n,rows,fin=.105,style='neutral',base=None):
  holes.append((l,r))
  s(base or mat,l,r,b,z,-.27,0);s(mat,l,r,t,h,-.27,0)
  glass(f,l,r,z,t,n,rows,fin=fin,style=style)
 if y>98 and w>14:
  # Rails carry across the window line behind both piers. Small kick panel only.
  opening(.78,16.96,b+.11,b+3.64,13,6,.085,'street','Base')
  # Deep aluminum header over the glass.
  s('Hem',.78,16.96,b+3.65,b+3.70,-.05,.084)
  s('Bead',.78,16.96,b+3.68,b+3.704,.084,.106)
  for z in [1.2,2.4]:
   s('Joint',16.96,19.8,b+z-.007,b+z+.007,0,.006)
  s('Bead',16.96,19.8,b,b+.067,0,.019)
  left,right=S.opening
  holes.append((23.35+left,23.35+right))
  s('Stone',23.35+left,23.35+right,b+2.80,h,-.27,0)
  curtain(D)
  canopy(sign)
 elif abs(x-35)<.04 and y>87 and w>10:
  # 0947 lawn return, below existing sloping lantern.
  opening(.26,w-.64,37.22,h-.22,7,5,.126,'tower','Split')
  s('Cap',.25,w-.63,37.155,37.219,-.17,.045)
 elif y>99 and w>3:
  opening(1.17,1.89,b+.78,h-1.05,1,5,.06,'street','Base')
  s('Base',0,w,b,b+.65,-.012,.023)
 elif abs(x-56.4)<.01 and w>12:
  mat='Brick'
  opening(3.74,5.11,b+.18,h-2.03,1,6,.103,'court','Cap')
  opening(5.73,w-1.72,b+.18,h-2.03,8,6,.146,'court','Cap')
  opening(w-1.32,w-.18,b+.18,h-2.03,1,6,.104,'court','Cap')
  s('Brick',0,w,h,h+.31,-.22,.018)
  s('Cap',-.01,w+.01,h+.31,h+.446,-.082,.037)
  s('Hem',-.01,w+.01,h+.445,h+.474,-.11,.056)
  s('Ashlar',0,w,h-1.68,h-1.26,-.022,.028)
  for a,c in holes:
   s('Cap',a,c,h-2.00,h-1.68,-.02,.03)
  # Projecting pale belt and recessed expansion joint visible on the left pier
  for a,c in [(0,3.74),(5.11,5.73),(w-1.72,w-1.32)]:
   s('Base',a,c,b+1.19,b+1.29,-.01,.11)
   s('Ashlar',a,c,b+1.28,b+1.325,-.02,.136)
  s('Joint',1.46,1.478,b,h,-.016,.006)
  for a in [4.4,6.52]:
   tube(f,'Hem',(a,0,h-1.82),(a,.17,h-1.86),.046)
   tube(f,'Dark',(a,.16,h-1.86),(a,.23,h-1.89),.068)
  sign(f,.55,9.14,h-.87,.368,.009)
 elif abs(y-7.88)<.05 and 40<x<55:
  mat='Brick'
  s('Ashlar',0,w,h-1.68,h-1.26,-.03,.028)
  s('Base',0,w,b+1.19,b+1.31,-.03,.106)
  s('Brick',0,w,h,h+.30,-.025,.02)
 elif 25<y<26 and 58<x<63:
  l,r=P.opening
  holes.append((w/2+l,w/2+r))
  s('Stone',w/2+l,w/2+r,43.19,h,-.27,0)
  curtain(P)
 elif 57.4<x<58.1 and 25.35<y<25.7:
  return_lights(f,b,w)
  return
 elif x>74 and y>29 and w>8:
  # East return of the diagonal monitor in the September 2015 view
  mat='Ashlar'
  opening(w*.44,w*.44+1.06,b+.18,h-.97,1,6,.042,'side')
 elif x>71 and 36<y<42 and w>5:
  mat='Ashlar'
  opening(.19,w-.86,b+.63,b+4.44,4,6,.12,'side','Base')
  s('Cap',0,w,h-.62,h,-.024,.032)
 elif 18<y<35 and x>64 and w>7:
  mat='Ashlar'
  if x<69:
   return_lights(f,b,.89)
   holes.append((0,.89))
  opening(1.1,w-1.1,b+.84,h-.34,6,7,.12,'tower','Base')
  screen(f,1.1,w-1.1,b+.84,h-.34)
 elif x>70 and 42<y<53:
  mat='Brick'
  s('Ashlar',0,w,h-1.13,h-.76,-.03,.029)
 elif w>6 and x<5 and y<40:
  opening(1.2,w-1.2,b+.96,min(h-.45,b+5.9),round(w/1.55),6)
 elif w>8 and y<90:
  for j in range(max(1,int(w/11))):
   a=w/max(1,int(w/11))
   opening(a*j+1.6,a*(j+1)-1.6,b+.98,b+3.92,max(3,round((a-3)/1.55)),5)
 elif 2.8<w<4.2 and y>45 and (x<23 or x>66):
  opening(.28,w-.28,b+.28,min(b+3.3,h-.2),2,5)
 prev=0
 for l,r in holes+[(w,w)]:
  assert l>=prev and r<=w
  s(mat,prev,l,b,h,-.27,0);prev=r
 if not (y>98 or 25<y<26 or mat=='Brick'):s('Base',0,w,b,b+.14,-.03,.024)
