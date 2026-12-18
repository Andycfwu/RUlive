"""Local edits. Runs follow the outward winding of the existing roof polygons."""
from detail import *
from controls import edge,patio,rim,trials
import sys
study='--study' in sys.argv
# The second export tests possible apertures. Never stack these full buildings.
def rimcap(f,l,r,h):
 s=f.slab
 s('Stone',l,r,h-.01,h+.27,-.24,0)
 s('Cap',l,r,h+.27,h+.355,-.265,.042)
 s('Hem',l,r,h+.352,h+.373,-.27,.053)

def bay(f,l,r,z,t,n,rows,depth=.32,face='Stone',fin=.085):
 """Glazed inset with soffit, projecting stone cheeks and a folded metal drip."""
 s=f.slab
 s(face,l-.048,l,z-.03,t+.03,-depth-.08,0)
 s(face,r,r+.048,z-.03,t+.03,-depth-.08,0)
 s('Reveal',l,r,t,t+.033,-depth-.07,-.004)
 s('Sill',l,r,z-.078,z-.036,-depth-.05,.033)
 glass(f,l,r,z,t,n,rows,-depth,fin,'tower')

def band(f,l,r,z):
 s=f.slab
 s('Joint',l,r,z-.014,z+.007,-.009,.008)
 s('Stone',l,r,z+.007,z+.035,-.022,.024)

def blades(f,l,r,lo,hi,count,out=.94):
 # Light folded perimeter with real air gaps between slats.
 s=f.slab
 for z in np.linspace(lo,hi,count):
  for x in np.linspace(l+.036,r-.036,4):
   s('Reveal',x-.022,x+.022,z-.102,z-.027,-.31,out-.04)
   s('Hem',x-.037,x+.037,z-.19,z+.041,-.32,-.25)
  for d in np.linspace(-.17,out-.137,7):
   s('Frame',l,r,z-.025,z+.015,d,d+.092,.022)
  s('Anodized',l-.035,r+.035,z-.05,z+.042,out-.033,out)
  s('Hem',l,r,z-.06,z-.043,out-.056,out-.009)

def louver(f,l,r,z,t,d,rows):
 s=f.slab
 s('Gasket',l,r,z,t,d-.10,d)
 for i in np.linspace(l,r,1+int(np.ceil((r-l)/1.45))):
  s('Hem',i-.026,i+.026,z,t,d-.02,d+.092)
 for a in np.linspace(z+.05,t-.048,rows):
  s('Bead',l,r,a-.019-d*.36,a+.018-d*.36,d,d+.091,.36)
 for a in (z,t):s('Frame',l-.03,r+.03,a-.037,a+.037,d-.043,d+.11)

def frame_leaf(f,x,w,d,h,n):
 s=f.slab
 l,r=x-w/2,x+w/2
 s('Base',l,r,34,h-.023,d-.12,d+.045)
 s('Sill',l,r,h-.023,h,d-.13,d+.084)
 s('Hem',l-.02,r+.02,h+2.26,h+2.34,d-.056,d+.081)
 for j in range(n):
  a=l+j*w/n;b=l+(j+1)*w/n
  s('Shadow',a,b,h+.015,h+2.26,d-.037,d)
  for q in [a,b]:
   s('Gasket',q-.043,q+.043,h+.006,h+2.26,d-.02,d+.045)
   s('Anodized',q-.037,q+.037,h+.006,h+2.26,d+.04,d+.113)
  for lo,hi in [(.009,.205),(.85,.902),(1.63,1.67),(2.14,2.26)]:
   s('Anodized',a+.04,b-.04,h+lo,h+hi,d-.009,d+.071)
  xx=b-.126 if not j else a+.126
  for dz in [.81,1.15]:tube(f,'Hem',(xx,d,h+dz),(xx,d+.13,h+dz),.017,8)
  tube(f,'Anodized',(xx,d+.13,h+.795),(xx,d+.13,h+1.165),.019,10)

def balcony():
 f=patio;s=f.slab
 z=35.26;H=44.34
 # Additional measured roof projection between GIS rim and outer cap. Keep original ring anchors.
 end=uv[63,1]
 outline2=Polygon([uv[64],uv[63],[.04,end],[.04,21.90],[rim,21.9],[rim,42.28]])
 top(outline2,H)
 for a,b in [(uv[64],[rim,42.28]),([rim,21.9],[.04,21.90]),([.04,21.90],[.04,end]),([.04,end],uv[63])]:
  q=Run(a,b)
  q.slab('Split',0,q.w,34,35.79,-.215,0)
  q.slab('Stone',0,q.w,35.79,H,-.215,0)
  rimcap(q,0,q.w,H)
 rimcap(f,0,f.w,H)
 l,r=3.21,18.65
 for a,b in [(0,l),(r,f.w)]:
  s('Split',a,b,34,35.79,-.26,.022)
  s('Cap',a,b,35.79,35.842,-.25,.043)
  if a==0:
   slots(f,a,b,.98,1.94,35.842,H)
  else:s('Stone',a,b,35.84,H,-.23,0)
  for y in [36.47,38.27,40.07,41.87,43.67]:
   if a==0 and (36.08<y<38.67 or 40.22<y<42.81):
    band(f,a,.98,y);band(f,1.94,b,y)
   else:band(f,a,b,y)
 # Recessed curtain wall has separate upper/lower head rails and a recessed opaque floor edge.
 for a in [l,r]:s('Stone',a-.047,a+.047,34,H,-.81,.005)
 s('Stone',l,r,43.58,H,-.78,.0)
 s('Ashlar',l,r,43.52,43.58,-.79,.01)
 s('Fold',l,r,39.49,39.88,-.79,-.655)
 for y in [39.49,39.86]:s('Frame',l,r,y-.038,y+.038,-.68,-.54)
 def glazing(a,b,y,t,n,rows):
  from copy import copy
  g=copy(f);g.a=g.a-.515*f.v
  glass(g,a,b,y,t,n,rows,-.165,.035,'side')
 cuts=[l]
 if trials:
  for name,_,x,w,d,h,n in trials[:2]:
   cuts.extend([x-w/2,x+w/2])
   frame_leaf(f,x,w,d,h,n)
 cuts.append(r)
 for i,(a,b) in enumerate(zip(cuts,cuts[1:])):
  if i%2:glazing(a,b,z+2.366,39.49,1,3)
  else:
   s('Split',a,b,34,z+.40,-.87,-.58)
   glazing(a,b,z+.4,39.49,max(1,round((b-a)/1.41)),6)
 # Upper lights align over the single lower leaves. Solid central spine.
 for i,(u,v) in enumerate(zip(cuts,cuts[1:])):
  if i==2:
   s('Stone',u+.91,v-.91,39.88,43.52,-.83,-.56)
   for j in (u,v-.91):glazing(j,j+.91,39.88,43.52,1,7)
  elif i%2:
   glazing(u,v,39.88,42.05,1,1)
   glazing(u,v,42.05,43.52,1,3)
   for j in (u,v):s('Anodized',j-.048,j+.048,39.88,42.1,-.64,-.48)
  else:glazing(u,v,39.88,43.52,round((v-u)/1.45),7)
 # Slab surface and perimeter upstand are different return bands. Guard height estimated.
 a,b=5.32,12.45
 s('Base',a,b,39.48,39.82,-.74,1.708)
 s('Hem',a-.025,b+.025,39.448,39.489,-.70,1.71)
 for x in np.linspace(a+.12,b-.12,5):
  s('Bead',x-.019,x+.019,39.439,39.45,-.68,1.72)
 s('Cap',a,b,39.82,39.85,-.70,1.72)
 s('Stone',a-.06,b+.06,39.375,40.15,1.708,1.89)
 s('Cap',a-.078,b+.078,40.15,40.20,1.705,1.91)
 for x in (a,b):
  s('Stone',x-.06,x+.06,39.38,40.15,-.68,1.708)
  s('Cap',x-.078,x+.078,40.15,40.2,-.68,1.705)
  for d in np.linspace(-.61,1.78,4):s('Hem',x-.019,x+.019,40.2,40.94,d-.021,d+.021)
  for y in [40.36,40.53,40.70,40.92]:s('Frame',x-.019,x+.019,y-.016,y+.016,-.68,1.835)
 for x in np.linspace(a,b,8):s('Hem',x-.022,x+.022,40.20,40.95,1.788,1.832)
 for y in [40.36,40.53,40.70,40.92]:s('Frame',a,b,y-.017,y+.017,1.796,1.837)
 s('Anodized',a-.03,b+.03,40.94,40.978,1.776,1.853)
 # Mesh guard, folded banner, grommets, wall washes.
 for y in np.linspace(40.26,40.86,9):s('Bead',a,b,y,y+.008,1.814,1.824)
 for x in np.linspace(a+.06,b-.06,66):s('Frame',x,x+.007,40.22,40.91,1.825,1.835)
 for y in [40.38,40.61,40.84]:
  for x in [a,b]:s('Anodized',x-.031,x+.031,y,y+.018,-.595,1.78)
 s('Claret',a+.16,b-.16,39.33,40.48,1.927,1.946)
 for x in np.linspace(a+.21,b-.21,10):
  for y in (39.37,40.44):s('Hem',x-.017,x+.017,y-.017,y+.017,1.876,1.952)
 # Coincident glyph coordinates retain an even ivory keyline.
 sign(f,a+1.04,b-1.04,39.42,.965,1.952,'Rutgers Zone','Type',9)
 sign(f,a+1.08,b-1.08,39.463,.88,1.967,'Rutgers Zone','Red',4)
 for x in [a+.63,b-.63]:
  for y in [39.69,40.13]:
   s('Type',x-.105,x+.105,y-.024,y+.024,1.946,1.96)
   s('Type',x-.024,x+.024,y-.11,y+.11,1.96,1.966)
 for x in np.linspace(a+.62,b-.62,5):
  for d in (.01,1.15):
   for m,y,rad in [('Frame',39.423,.091),('Lens',39.418,.071)]:
    tube(f,m,(x,d,y),(x,d,y+.026 if m=='Frame' else y+.005),rad,10)
 for y0,y1,rad,m in [(34,35.76,.255,'Split'),(35.76,43.49,.22,'Cap'),(43.49,43.56,.25,'Hem')]:
  tube(f,m,(r-.28,-.19,y0),(r-.28,-.19,y1),rad,22)
 # Screen at the measured upper cluster around the retained Round 4 housing.
 q=Run([3.98,37],[3.98,33])
 louver(q,0,4,44.37,47.49,0,24)
 for a,b in [([4,33],[14,33]),([14,37],[4,37])]:
  louver(Run(a,b),0,10,44.39,47.47,.01,23)

def slots(f,l,r,a,b,z,h):
 s=f.slab
 for j,k in [(l,a),(b,r)]:s('Stone',j,k,z,h,-.27,0)
 for y,t in [(z,36.08),(38.67,40.22),(42.81,h)]:s('Stone',a,b,y,t,-.27,0)
 for y in [36.08,40.22]:bay(f,a,b,y,y+2.59,1,4,.19)

def corner(f,edge_id,h):
 w=f.w;s=f.slab
 z=35.78
 s('Split',0,w,34,z,-.28,.02)
 s('Cap',0,w,z,z+.065,-.28,.052)
 a,b=(.88,w-.81) if edge_id==59 else ((.54,w-.5) if edge_id in (53,57) else (.3,1.46))
 for l,r in [(0,a),(b,w)]:
  s('Stone',l,r,z+.065,h,-.29,0)
  for t in [36.5,38.3,40.1,41.9,43.7]:band(f,l,r,t)
 s('Stone',a,b,h-.52,h,-.26,0)
 bay(f,a,b,z+.07,h-.52,4 if edge_id!=61 else 1,10,.34)
 if edge_id in (53,57):
  blades(f,a,b,37.53,42.24,5)
  for x in (a,b):
   for z in np.linspace(37.53,42.24,5):
    tube(f,'Frame',(x,-.045,z+.395),(x,.66,z+.016),.021,7)

def wing(f,h,idx):
 s=f.slab;w=f.w
 # Ground slopes independently of the level bands.
 if idx==75:
  for a,b in [(0,w/2-.89),(w/2+.89,w)]:s('Base',a,b,34,36.53,-.25,0)
 else:s('Base',0,w,34,36.53,-.25,0)
 topwall=h
 low=36.53
 if idx in (71,75,79):
  # Existing offset runs have glazing. 0949 establishes the pair at the middle bay.
  a,b=.265,w-.265
  if idx==75:
   _,_,x,width,d,z,n=trials[-1]
   a,b=x-width/2,x+width/2
   frame_leaf(f,x,width,d,z,n)
   bay(f,a,b,z+2.38,h-.25,2,2,.18,'Brick')
  else:bay(f,a,b,low+.06,h-.25,3,5,.22,'Brick')
  for l,r in [(0,a),(b,w)]:s('Brick',l,r,low,h,-.3,0)
  s('Brick',a,b,h-.25,h,-.26,.0)
  s('Cap',0,w,h-.06,h+.016,-.28,.08)
  return
 if idx in (73,77,81):
  gaps=[]
  for x in {73:[.27*w,.63*w],77:[.85*w],81:[.69*w]}[idx]:gaps.append((x-.46,x+.46))
  cursor=0
  for a,b in gaps:
   s('Brick',cursor,a,low,topwall,-.24,0)
   bottom,head=(37.25,38.17)
   s('Brick',a,b,low,bottom,-.24,0)
   bay(f,a,b,bottom,head,1,1,.2,'Brick')
   s('Brick',a,b,head,h,-.255,0)
   s('Cap',a-.042,b+.042,bottom-.085,bottom-.031,-.035,.094)
   cursor=b
  s('Brick',cursor,w,low,h,-.24,0)
 elif idx in (70,72,74,76,78,80):
  for i,j in [(0,.32),(w-.32,w)]:s('Brick',i,j,low,h,-.25,0)
  s('Brick',.32,w-.32,low,36.86,-.22,0)
  bay(f,.32,w-.32,36.86,h-.48,1,4,.16,'Brick')
  s('Brick',.32,w-.32,h-.48,h,-.23,0)
 else:s('Brick',0,w,low,h,-.24,0)
 if w>.03:
  s('Ashlar',0,w,36.59,36.70,-.014,.072)
  s('Cap',0,w,36.70,36.74,-.01,.105)
  if h>40:s('Ashlar',0,w,39.59,39.86,-.02,.018)
def crossing(f,h,idx):
 # The common edge itself is excluded from this function.
 s=f.slab;w=f.w
 if idx==51:
  s('Split',0,w,34,35.78,-.25,.014)
  for l,r in [(0,.48),(w*.5-.22,w*.5+.22),(w-.48,w)]:s('Stone',l,r,35.78,h,-.31,0)
  for l,r in [(.48,w*.5-.22),(w*.5+.22,w-.48)]:
   bay(f,l,r,35.78,39.35,3,6)
   s('Stone',l,r,39.35,h,-.32,0)
  for z in [40.15,41.95,43.75]:band(f,0,w,z)
  return
 # Ground-floor candidate, clear of the closed upper junction and of the original arcade.
 _,_,x,width,d,z,n=trials[2 if idx==49 else 3]
 a,b=x-width/2,x+width/2
 l,r=x-1.21,x+1.21
 for i,j in [(0,l),(r,w)]:
  if j-i>2.5:
   s('Split',i,j,34,35.78,-.28,0)
   for p,q in [(i,i+.32),(j-.55,j)]:s('Stone',p,q,35.78,h,-.26,0)
   bay(f,i+.32,j-.55,35.78,39.31,3,6)
   s('Stone',i+.32,j-.55,39.31,h,-.24,0)
  else:
   s('Split',i,j,34,35.78,-.61,0)
   s('Stone',i,j,35.78,h,-.61,0)
 for q in (l,r):s('Reveal',q-.024,q+.024,z,39.28,d-.08,-.008)
 for i,j in [(l,a),(b,r)]:
  s('Base',i,j,34,z,d-.12,d+.03)
  s('Vision',i,j,z,z+2.34,d-.045,d)
  for t in [.07,.8,1.56,2.3]:s('Frame',i,j,z+t-.024,z+t+.024,d,d+.077)
  for p in [i,j]:s('Anodized',p-.028,p+.028,z,z+2.35,d,d+.096)
 frame_leaf(f,x,width,d,z,n)
 s('GlassTransom',l,r,z+2.34,z+2.67,d-.04,d)
 s('Anodized',l,r,z+2.655,z+2.73,d-.05,d+.083)
 s('Claret',l,r,z+2.73,39.28,d-.04,d+.07)
 for p in [l,(l+r)/2]:s('Red',p+.008,p+1.202,z+2.75,39.25,d+.07,d+.11)
 s('Stone',l,r,39.28,h,d-.09,0)
 s('Cap',l-.035,r+.035,39.27,39.36,d-.08,.14)

def service(f,h,idx):
 s=f.slab;w=f.w
 if idx==3:
  # Keep the old window rhythm outside the end of the service court.
  start=5.35
  s('Base',start,w,34,36.67,-.24,0)
  s('Brick',start,w,36.67,37.65,-.28,0)
  bay(f,start+1.60,w-1.60,37.65,40.59,7,5,.22,'Brick')
  for i,j in [(start,start+1.6),(w-1.6,w)]:s('Brick',i,j,37.65,40.59,-.26,0)
  s('Brick',start,w,40.59,h,-.26,0)
  # Low return under the independent roof break. No loading leaf assumed.
  s('Base',0,start,34,35.69,-1.63,-1.38)
  # 0965 recessed service leaf. Rough anchor only.
  s('Brick',1.52,start,35.69,39.12,-1.63,-1.38)
  s('Brick',0,.45,35.69,39.12,-1.63,-1.38)
  s('Brick',.45,1.52,37.96,39.12,-1.63,-1.38)
  s('Hem',.45,1.52,35.69,37.96,-1.63,-1.43)
  s('Base',.51,1.46,35.71,37.9,-1.43,-1.419)
  s('Reveal',.18,start-.18,39.05,39.09,-1.38,-.01)
  s('Brick',0,start,39.12,h,-1.56,0)
  s('Ashlar',0,start,39.09,39.22,-1.55,.105)
  for x in [0,start-.18]:s('Brick',x,x+.18,34,39.17,-1.53,0)
  louver(f,.27,start-.28,39.32,40.39,.026,10)
  return
 if idx==5:
  s('Brick',0,w,34,36.12,-.25,0)
  for i,j in [(0,.13),(w-.13,w)]:s('Brick',i,j,36.12,h,-.28,0)
  bay(f,.13,w-.13,36.12,38.48,4,3,.16,'Brick')
  s('Hem',.13,w-.13,38.48,h,-.26,0)
  louver(f,.13,w-.13,38.56,39.72,.02,9)
  return
 if idx in (9,13):
  s('Base',0,w,34,35.72,-.3,0)
  s('Brick',0,w,35.72,h,-.29,0)
  s('Ashlar',0,w,36.8,36.99,-.02,.04)
  s('Cap',0,w,39.78,39.9,-.02,.18)
  louver(f,.17,w-.17,38.61,39.72,.02,11)
  return
 # Retain unverified service apertures, replace the finish and separate the upper course.
 a,b=1.60,w-1.60
 s('Base',0,w,34,35.78,-.27,0)
 if w>8:
  z,t=36.24,39.18
  s('Brick',0,w,35.78,z,-.23,0)
  for l,r in [(0,a),(b,w)]:s('Brick',l,r,z,t,-.24,0)
  bay(f,a,b,z,t,max(3,round((b-a)/1.55)),5,.25,'Brick')
  s('Brick',0,w,t,h,-.27,0)
  s('Ashlar',0,w,39.59,39.91,-.014,.026)
  s('Cap',0,w,z-.11,z-.07,-.014,.069)
 else:
  s('Brick',0,w,35.78,h,-.23,0)
  s('Ashlar',0,w,39.62,39.92,-.02,.027)

def return_bay(f,h):
 # The low roof is a narrow (0–110 mm) sliver here. Turn out a separate glazed frame.
 s=f.slab;w=f.w
 s('Split',0,w,34,35.89,-.28,.35)

 from copy import copy
 g=copy(f);g.a+=.35*f.v
 for a,b in [(0,2.95),(w-3.65,w)]:
  slots(g,a,b,a+.84,a+1.73,35.89,44.34)
 bay(g,2.95,w-3.65,35.89,43.52,8,11,.22)
 tube(g,'Cap',(.43,.23,35.26),(.43,.23,43.52),.22,18)
 g.slab('Stone',2.95,w-3.65,43.52,44.34,-.54,0)
 g.slab('Stone',0,w,44.34,44.61,-.48,0)
 g.slab('Cap',0,w,44.61,44.72,-.51,.057)

def extra_roofs():
 # Three raised bands behind the lower projections, registered to the actual returns.
 for y in (49.05,63.83,78.54):
  q=Run([23.22,y+2.00],[23.22,y-2.00]);s=q.slab
  s('Ashlar',0,4,40.94,41.066,-.78,.037)
  s('Brick',0,4,41.066,42.47,-.75,0)
  s('Cap',-.04,4.04,42.47,42.55,-.73,.037)
 for x,y in [(69.85,48.42),(68.05,62.64),(66.31,78.12)]:
  q=Run([x,y-1.87],[x,y+1.87]);s=q.slab
  s('Ashlar',0,q.w,41.035,42.91,-.85,0)
  s('Cap',-.04,q.w+.04,42.91,42.99,-.88,.05)
  louver(q,.19,q.w-.19,41.6,42.76,.025,11)

def index_run(f):
 # Match original GIS edges even where a Shapely split trims an endpoint.
 if f.w<.09:return None
 q=f.a+f.u*f.w/2
 for i in (*range(3,16),45,49,51,53,57,59,61,63,68,*range(69,82)):
  run=edge(i)
  if (abs((q-run.a)@run.v)<.0001 and 0<(q-run.a)@run.u<run.w and run.u@f.u>.99999):return i
 return None

def fixed_crossing():
 # Reversible fixed glazing on the 4160 ground wall. No cut or alteration to the shared plane.
 from copy import copy
 f=edge(47);s=f.slab;w=f.w
 s('Split',.025,w-.025,35.25,35.76,.008,.202)
 for l,r in [(.025,.365),(w-.365,w-.025)]:
  s('Base',l,r,35.20,35.805,-.024,.25)
  s('Stone',l,r,35.805,39.34,-.018,.22)
  s('Cap',l-.018,r+.018,35.79,35.84,.022,.265)
 g=copy(f);g.a=g.a+.203*f.v
 glass(g,.365,w-.365,35.84,37.95,4,4,-.126,.034,'side')
 s('Claret',.365,w-.365,37.98,39.28,.028,.14)
 for l,r in zip(np.linspace(.365,w-.365,4)[:-1],np.linspace(.365,w-.365,4)[1:]):
  s('Red',l+.01,r-.01,38.01,39.25,.14,.179)
 s('Cap',.02,w-.02,39.28,39.36,-.02,.254)

def lawn():
 # 0947 and 0927, class 6 beam strip. Pier centerlines interpolated.
 s=S.slab
 s('Stone',1.788,8.77,40.45,41.59,1.32,1.92)
 s('Cap',1.819,8.81,41.59,41.66,1.28,1.96)
 for x in [3.86,6.18,8.5]:
  s('Split',x-.282,x+.282,34.8,37.11,1.338,1.902)
  s('Stone',x-.27,x+.27,37.11,40.45,1.35,1.89)
  for z in [37.12,38.27,39.42]:s('Joint',x-.273,x+.273,z,z+.017,1.347,1.893)
