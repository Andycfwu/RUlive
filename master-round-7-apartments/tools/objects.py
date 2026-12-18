"""Fixture primitives adapted from Carr. Local metre coordinates."""
from sitebuild import *
from math import sin,cos,pi,sqrt
from random import Random


rng=Random(4179);U=rng.uniform
verts=defaultdict(list);log=[];tag='Courts'
surface=ground()
def grade(x,y):
 h=inlays.sample([x,y])[0]
 # Existing door landings can sit above a soil inlay. The new ties,
 # however, physically replace the old surface, including high edges.
 if not np.isfinite(h):h=surface.sample([x,y])[0]
 elif not tie_area.covers(Point(x,y)):h=max(h,surface.sample([x,y])[0])
 assert np.isfinite(h),(x,y)
 
 return float(h)
def at(x,y,z=None,a=0,label=None):
 global origin,rot
 if z is None:z=grade(x,y)
 origin=np.array([x,y,z]);rot=np.array([[cos(a),sin(a),0],[-sin(a),cos(a),0],[0,0,1]])
 if label:
  log.append([group,label,*np.round([x,y,*en([x,y]),z,a],5)])
def face(c,*points):
 p=np.array(points)@rot+origin
 for j in range(1,len(p)-1):verts[tag,group].append((c,p[[0,j,j+1]]))
def box(c,x,y,z,w,d,h):
 # bottom at z
 a,b=x-w/2,x+w/2;l,r=y-d/2,y+d/2
 ring=[(a,l,z),(b,l,z),(b,r,z),(a,r,z)]
 top=[(i,j,z+h) for i,j,k in ring]
 face(c,*top);face(c,*ring[::-1])
 for i in range(4):face(c,ring[i-1],ring[i],top[i],top[i-1])
def tube(c,p,q,r,s=None,n=8):
 p,q=np.array(p),np.array(q);v=q-p;v=v/np.linalg.norm(v)
 a=np.cross(v,[1,0,0] if abs(v[0])<.86 else [0,1,0]);a/=np.linalg.norm(a);b=np.cross(v,a)
 dirs=[a*cos(i*2*pi/n)+b*sin(i*2*pi/n) for i in range(n)]
 A=[p+r*t for t in dirs];B=[q+(s if s!=None else r)*t for t in dirs]
 for i in range(n):face(c,A[i-1],A[i],B[i],B[i-1])
 face(c,*A[::-1]);face(c,*B)
def disc(c,x,y,z,r,h,s=None,n=16):tube(c,(x,y,z),(x,y,z+h),r,s,n)
iron='293137';gray='4d5355';red='b62b40';light='aeb1ad';tan='bdac96'
def grass(x,y,z,size=1,green=False,count=42):
 at(x,y,z)
 for j in range(count):
  a=U(0,2*pi);u,v=cos(a),sin(a);r=U(.01,.15)*size;W=U(.011,.028)*size
  h=U(.28,.76)*size;d=U(.13,.46)*size
  c=rng.choice(['6c8040','9bad54','51652c','77964c'] if green else ['c79754','a37a40','dcc081','bea068','e1bc77'])
  def pt(length,width,H):return (u*length-v*width,v*length+u*width,H)
  l=pt(r,-W,-.035);b=pt(r,W,-.035);m=pt(r+d*.39,-W*.65,h*.68);n=pt(r+d*.39,W*.65,h*.68)
  face(c,l,b,n,m);face(c,m,n,pt(r+d,0,h))
@lru_cache(None)
def rgb(c):
 a=np.array(list(bytes.fromhex(c)))/255
 return np.where(a<.04045,a/12.92,((a+.055)/1.055)**2.4)
white='f1eee3';black='191e22'
def stroke(c,pts,r=.015,n=6):
 for a,b in zip(pts,pts[1:]):tube(c,a,b,r,n=n)
def cafe(x,y,angles):
 iron="c8c6b9";black="aaa99f";gray="dfdfd9"
 z=grade(x,y)
 at(x,y,z,0,'round cafe table')
 disc(iron,0,0,.682,.452,.042,n=28)
 disc('d7d6cd',0,0,.724,.442,.006,n=28)
 for k in range(-8,9):
  u=k*.049;box(black,u,0,.73,.009,2*sqrt(.44**2-u*u),.002)
 for i in [-1,1]:
  for j in [-1,1]:
   stroke(black,[(i*.30,j*.30,-.003),(i*.13,j*.13,.36),(i*.255,j*.255,.69)],.019)
   tube(gray,(0,0,.37),(i*.13,j*.13,.37),.012,n=5)
 for angle in angles:
  u,v=cos(angle),sin(angle);X=x+u*.754;Y=y+v*.754
  at(X,Y,grade(X,Y),angle-pi/2,'chair')
  disc('c2c2ba',0,0,.413,.218,.026,n=16)
  for i in [-1,1]:
   for j in [-1,1]:
    tube(iron,(i*.213,j*.209,-.004),(i*.15,j*.13,.432),.014,n=6)
   stroke(iron,[(i*.176,-.095,.425),(i*.221,-.15,.587),(i*.222,-.091,.649),(i*.217,.121,.61),(i*.16,.133,.429)],.013)
  # Curved open metal backs with a narrow band of mesh slats.
  def arc(a):return (.21*cos(a),.115+.12*sin(a),.581+.215*sin(a))
  stroke(iron,[arc(a) for a in np.linspace(0,pi,10)],.017)
  for j in range(1,10):
   p=arc(j*pi/10);tube(gray,(p[0]*.86,p[1]*.82,.439),p,.009,n=4)
def tree(x,y,h,sign=1):
 # Fine December branches. 
 at(x,y,label='deciduous tree')
 def limb(p,a,v,length,r,n):
  q=p+np.array([cos(a)*cos(v),sin(a)*cos(v),sin(v)])*length
  if y>35 or x>150:q[:2]=np.clip(q[:2],-1.37,1.37)
  if 35<y<40:q[1]=min(1.16,q[1])
  
  tube('604f43' if n else '55463c',p,q,r,r*.58,5 if n<2 else 8)
  if n:
   for i in [-1,1]:
    limb(q,a+i*U(.41,1.13),U(.26,1.42),length*U(.53,.80),r*.54,n-1)
 forks=False
 p=np.array([0.,0.,-.10])
 for i in range(9):
  f=i/8
  z=h*((.092 if forks else .21)+f*.465)
  q=np.array([sign*(.05+f*.23+U(-.065,.065)),.175*sin(f*5+x)+U(-.061,.061),z])
  rad=h*(.018-.012*f)
  tube('58483f' if i%3 else '514339',p,q,rad+h*.0016,rad,10)
  a=i*2.399+U(-.64,.64)
  if forks and i==0:a=-1.78
  limb(q,a,U(.32,.82)+.35*f,h*(.313-.156*f)*U(.78,1.12),rad*.64,2 if h<4.8 else 3)
  p=q
 limb(p,1.09,1.36,h*.177,h*.006,3)
 if forks:limb([0.,0.,-.045],1.7,1.27,h*.35,h*.014,4)
def bin_at(x,y):
 at(x,y,label='trash can')
 disc(iron,0,0,-.02,.245,.085);disc('161f25',0,0,.06,.227,.78,.27)
 for a in np.arange(24)*pi/12:
  tube(gray,(.23*cos(a),.23*sin(a),.05),(.274*cos(a),.274*sin(a),.82),.016,n=5)
 disc(iron,0,0,.81,.30,.058);disc(black,0,0,.87,.195,.005)
def rack(x,y,a):
 at(x,y,a=a,label='bike rack')
 pts=[(-1.52,0,-.04)]
 for j in range(11):
  for t in np.linspace(0,pi,8):
   pts.append((-1.52+.276*(j+.5-.5*cos(t)),0,(.69+.138*sin(t)) if j%2==0 else .34-.138*sin(t)))
 pts.append((1.516,0,-.04))
 stroke(light,pts,.026)
 for u in [-1.52,1.516]:disc(gray,u,0,-.016,.087,.04)
def lamp(x,y):
 at(x,y,grade(x,y),0,'pole light')
 for r,h,z in [(.166,.10,-.034),(.119,.35,.058),(.08,.105,.40),(.054,3.39,.48),(.19,.046,3.86),(.38,.035,4.215)]:disc(iron,0,0,z,r,h)
 disc('e0d8bd',0,0,3.90,.138,.315,.174);disc(iron,0,0,4.25,.38,.066,.12)
 for i in [-1,1]:box(iron,i*.153,0,3.9,.023,.024,.32)
 for h in [2.38,3.29]:box(iron,.256,0,h,.62,.031,.03)
 box('b31530',.32,0,2.39,.42,.025,.89)
 # Compact white lettering on the pole pennant
 for i,row in enumerate(('1111100','0110110','0110110','0111100','0110110','0110110','1110011')):
  for j,b in enumerate(row):
   if b=='1':box('f4ebe5',.32+(j-3)*.04,0,3.005-.043*i,.040,.028,.043)
 # small white stripe at hem
 box('ecdac8',.32,0,2.46,.418,.029,.018)
steel='b3b3ad'
def post(x,y,a=0,reader=False):
 at(x,y,a=a,label='door control post' if reader else 'bollard')
 box(gray,0,0,-.02,.18,.18,.045)
 if reader:
  box(steel,0,0,0,.105,.095,.985)
  box(gray,0,0,.98,.15,.13,.115)
  box(iron,0,-.069,1.042,.112,.018,.076)
  box('82b1a2',0,-.081,1.079,.044,.004,.007)
 else:
  disc(steel,0,0,0,.065,.864,n=12)
  disc('767c80',0,0,.864,.065,.016,.05)
def waste(x,y):
 at(x,y,label='ribbed waste bin')
 disc('696f73',0,0,-.028,.225,.80,.248)
 for i in range(22):
  a=i*pi/11
  tube('b1b4b4',(.225*cos(a),.225*sin(a),.026),(.262*cos(a),.262*sin(a),.80),.022,n=5)
 disc(steel,0,0,.765,.298,.064);disc('393c3a',0,0,.829,.194,.008)
 disc(steel,0,0,.836,.218,.025,.165);disc('444643',0,0,.861,.13,.007)
def urn(x,y):
 at(x,y,label='planter')
 disc('d1cbb8',0,0,-.011,.258,.684,.42,20)
 for r,z in [(.393,.56),(.42,.67)]:disc('e2dcca',0,0,z,r,.058,n=20)
 disc('534337',0,0,.725,.362,.008,n=20)
def folded(x,y):
 at(x,y,label='folded umbrella')
 disc(gray,0,0,-.028,.295,.075);disc(steel,0,0,.03,.031,2.38)
 for i in range(12):
  def panel(j):
   a=j*pi/6;u,v=cos(a),sin(a)
   return [(u*r,v*r,z) for r,z in ((.17,1.02),(.071,1.57),(.147,1.97),(.052,2.37))]
  a=panel(i);b=panel(i+1)
  for j in range(3):
   p=(np.array(a[j])+b[j])/2;p[:2]*=1.31
   q=(np.array(a[j+1])+b[j+1])/2;q[:2]*=1.31
   face('b51e39',a[j],p,q,a[j+1]);face('8d1524',p,b[j],b[j+1],q)
 disc('7b1e2b',0,0,1.53,.104,.07)
def screen(x,y):
 at(x,y,label='rear service screen')
 for u in [-2,-1,0,1,2]:box('26282b',u,0,-.08,.076,.085,2.02)
 for j in range(50):box('373736',-1.96+j*.08,0,0,.072,.036,1.91)
 for i in (0,1):
  for j in range(16):box('373736',-2,.03+j*.081,0,.04,.076,1.9)
  at(x+4,y,grade(x+4,y))
def rail():
 # Seat each foot on the modeled parking approach.
 x=-20.45
 for y in (57.09,58.31,59.51):
  at(x,y,label='parking rail support')
  disc(steel,0,0,-.016,.025,.96,n=9)
  disc(gray,0,0,-.006,.059,.041)
 z=grade(x,57.09);at(x,57.09,z)
 stroke(steel,[(0,0,.81),(0,0,.94),(0,.06,.98),(0,2.36,.985),(0,2.42,.935),(0,2.42,.82)],.031,8)
 for j in range(32):
  X=-21.1+.2*j;at(X,56.51,label='drain section')
  box('302e2c',0,0,-.012,.2,.153,.018)
  for k in range(5):box('75716b',-.08+k*.04,0,.006,.008,.153,.005)
def racks(x,y,count):
 for j in range(count):
  Y=y+.89*j
  at(x,Y,a=pi/2,label='cycle stand')
  p=[(-.29,0,-.032),(-.29,0,.54)]
  for a in np.linspace(0,pi,9)[1:]:
   p.append((-.29*cos(a),0,.54+.215*sin(a)))
  p.append((.29,0,-.032));stroke('c1bec0',p,.025,7)
  for i in (-1,1):disc(gray,i*.29,0,-.016,.062,.035,n=8)
def furnishings():
 global group
 group='Shopfronts'
 for x,y in [(-109.3,-55.53),(-109.22,-61.17),(-109.24,-49.13),(-87.17,-8.11)]:
  cafe(x,y,[-.78,.88,2.82]);folded(x,y)
 cafe(-80.02,-8.33,[0,pi,-pi/2])
 for y in [-4.98,-2.56]:cafe(-76.17,y,[-.98,.98,pi])
 for x,y in [(-106.6,-58.63),(-106.45,-31.28),(-81.04,-16.76)]:urn(x,y)
 for x,y in [(-106.29,-55.24),(-106.92,-55.19)]:waste(x,y)
 rack(-108.94,-16.49,pi/2)
 for y in (-16.63,-19.37,-22.11):post(-76.01,y)
 screen(-134.23,-108.23)
 group='B entrances'
 post(-18.40,38.61,reader=True);post(-19.22,55.28,pi,True)
 for y in [35.24,37.31]:post(-21.14,y)
 for x,y in [(-21.93,38.42),(-22.55,38.42),(-20.2,55.34),(-20.85,55.34)]:waste(x,y)
 rail()
 for x in [-32.59,14.34,23.87]:lamp(x,56.99)
 group='C entrances'
 post(156.71,38.62,0,True);post(154.21,55.37,pi,True)
 for x,y in [(153.27,38.49),(157.65,55.43),(158.27,55.43)]:waste(x,y)
 for x in (115.33,136.92,159.25,176.52):lamp(x,56.43)
 for y,count in [(13.14,5),(21.41,5),(26.61,3),(31.01,5)]:racks(165.41,y,count)
def thicket(x,y,size):
 at(x,y,label='shrub')
 for j in range(10):
  a=U(0,pi*2);u,v=cos(a),sin(a);r=U(.12,.4)*size;z=U(.32,.69)*size
  c=rng.choice(['745440','573e2f','83573f','6b4937'])
  m=(u*r*.53,v*r*.53,z*.65)
  tube(c,(.05*u,.05*v,-.03),m,.017,.009,4)
  tube(c,m,(u*r,v*r,z),.01,.006,4)
  for k in (-1,1):
   loc=(u*r*.84-v*.094*k,v*r*.84+u*.094*k,z*.9)
   tip=(loc[0]+u*.085,loc[1]+v*.07,loc[2]+.12)
   tube(c,m,tip,.009,.003,4)
   face(c,loc,(loc[0]-.026,loc[1]+.013,loc[2]+.022),tip)
def planting():
 global group
 group='Court Planting'
 for x,y in [(158.7,17.6),(159,24.3),(159.2,30),(-21.4,18.4),(-21.3,24.1),(-21.5,30.6)]:
  tree(x,y,U(4.14,4.74))
  at(x,y);disc('514539',0,0,-.026,.572,.039)
 for x in [116.26,124.53,133.32,141.68,148.35]:tree(x,36.84 if x==141.68 else 37.55,U(5.4,6.42))
 for x in [-12.75,-5.94,10.72,20.9]:tree(x,37.47,U(4.2,5.14))
 for x,y in [(-34.46,57.86),(-27.65,57.87),(20.17,57.43),(146,57.48),(165.34,57.58),(174.52,57.69)]:tree(x,y,U(5.12,6.82))
 for a,b,y in [(106,151,36.6),(-13,23,36.77),(-36,-22,56.7),(-14,25,56.7),(114,151,55.94),(161,180,55.93)]:
  for x in np.arange(a,b,.54):thicket(x,y+U(-.25,.25),U(.76,1.19))
 group='Plaza Planting'
 for x,y in [(-109,-27),(-108,-36.2),(-108,-45.56),(-108,-54.1),(-100.82,-13.24),(-91.98,-14.51),(-83.12,-14.05)]:
  for j in range(5):grass(x+U(-.91,.91),y+U(-.82,.82),grade(x,y),U(.42,.92),True,21)
 for x in [45.12,120.47,139.26,163.31]:
  for j in range(12):
   X=x+U(-1.66,1.66);Y=U(-10.63,-7.56)
   grass(X,Y,grade(X,Y),U(.53,1.06),False,22)
def generate():
 global inlays
 change,inlays=surface_build(surface)
 furnishings();planting()
 adds=additions
 for (_,k),vals in verts.items():
  name='Courts / '+k
  p=np.stack([v for c,v in vals]);col=np.stack([rgb(c) for c,v in vals])
  v=gl(p).astype('f')
  normals=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]);length=np.linalg.norm(normals,axis=1)
  ok=length>1e-10
  v=v[ok];nv=np.repeat(normals[ok]/length[ok,None],3,axis=0)
  adds[name]=emit(name,dict(POSITION=v,NORMAL=nv,COLOR_0=np.repeat(col[ok],3,axis=0),indices=np.arange(len(v)*3)))|dict(material='Fixtures')
  print(name,len(v))
 with open('assets/placements.csv','w') as f:
  wr=csv.writer(f);wr.writerow(['group','item','U','V','E','N','base_H','rotation_rad']);wr.writerows(log)
 Path('build/spec.json').write_text(json.dumps(dict(changed=change,added=adds)))
if __name__=='__main__':generate()
