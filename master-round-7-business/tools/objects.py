"""Fixture primitives adapted from Carr. Local metre coordinates."""
from sitebuild import *
from math import sin,cos,pi,sqrt
from random import Random


rng=Random(4181);U=rng.uniform
verts=defaultdict(list);log=[];tag='Rock'
surface=ground()
def grade(x,y):
 h=surface.sample([x,y])[0]
 assert np.isfinite(h),(x,y)
 if sh.contains_xy(relief.bounds,x,y):h+=relief.lift(np.array([[x,y]]))[0]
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
 z=grade(x,y)
 at(x,y,z,0,'round cafe table')
 disc(iron,0,0,.682,.452,.042,n=28)
 disc('424444',0,0,.724,.442,.006,n=28)
 for k in range(-8,9):
  u=k*.049;box(black,u,0,.73,.009,2*sqrt(.44**2-u*u),.002)
 for i in [-1,1]:
  for j in [-1,1]:
   stroke(black,[(i*.30,j*.30,-.003),(i*.13,j*.13,.36),(i*.255,j*.255,.69)],.019)
   tube(gray,(0,0,.37),(i*.13,j*.13,.37),.012,n=5)
 for angle in angles:
  u,v=cos(angle),sin(angle);X=x+u*.754;Y=y+v*.754
  at(X,Y,grade(X,Y),angle-pi/2,'chair')
  disc('33393c',0,0,.413,.218,.026,n=16)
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
  if x<0 or 34<x<38:q[0]=np.clip(q[0],-2.37,1.14)
  if x>90 and y>50:q[0]=min(q[0],1.38)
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
def beacon(x,y,a):
 at(x,y,a=a,label='crosswalk beacon')
 disc('8d8a82',0,0,-.04,.242,.095);disc('aca89f',0,0,.055,.173,.294,.139,8)
 disc(gray,0,0,.345,.083,.053);disc('9b9e9d',0,0,.39,.043,3.69)
 box(gray,0,0,1.26,.155,.158,.37)
 panel='daee26'
 for side in [-1,1]:
  for color,dy,r in [(iron,.059,.546),(panel,.062,.52)]:
   face(color,(0,dy*side,2.91+r),(-r,dy*side,2.91),(0,dy*side,2.91-r),(r,dy*side,2.91))
  def line(pts,r):stroke(black,[(s,.075*side,h+2.91) for s,h in pts],r,5)
  tube(black,(-.029,side*.073,3.133),(-.029,side*.088,3.133),.052,n=9)
  line([(-.02,.128),(.003,-.04)],.056)
  line([(-.02,.118),(-.137,.023),(-.197,.016)],.023)
  line([(0,.128),(.101,.054),(.111,-.034)],.025)
  line([(-.148,-.255),(.004,-.042),(.11,-.248)],.037)
  line([(-.16,-.927),(.121,-1.084),(.062,-.965)],.029)
  line([(.121,-1.084),(-.011,-1.084)],.029)
  for u in (-.198,.198):box('eab952',u,.099*side,2.197,.098,.016,.052)
 box(black,0,0,2.15,.679,.166,.112)
 box(iron,0,0,1.91,.66,.113,.338)
 box(panel,0,0,1.923,.625,.119,.29)
 box(iron,0,0,4.08,.34,.35,.036)
 for i in [-1,0,1]:box('2b4152',.103*i,0,4.117,.097,.316,.014)
def hydrant(x,y):
 at(x,y,label='hydrant')
 for r,h,z,c in [(.16,.107,-.036,iron),(.124,.54,.07,'c12330'),(.15,.056,.61,red),(.052,.065,.752,gray)]:disc(c,0,0,z,r,h)
 disc(red,0,0,.666,.138,.09,.076)
 for i in (-1,1):
  tube(red,(0,0,.444),(i*.187,0,.444),.072)
  tube(gray,(i*.182,0,.444),(i*.207,0,.444),.086,n=8)
def furnishings():
 global group
 group='Crossing'
 beacon(52.68,24.42,pi);beacon(39.85,30.18,0)
 for x in (39.94,52.56):
  for i in range(9):
   for j in range(30):
    u=x+(i-4)*.066;v=27.31+(j-14.5)*.066
    at(u,v);disc('cb765b',0,0,-.002,.014,.008,.009,5)
 group='Furniture'
 bin_at(59.08,20.68);rack(58.26,11.6,pi/2);rack(58.26,14.83,pi/2)
 for x,y in [(28.25,12.54),(31.34,13.11),(28.91,15.28),(66.26,41.93),(69.17,40.61)]:
  cafe(x,y,[U(-.21,.2)+j*pi*.66 for j in range(3)])
 bin_at(31.94,16.19);hydrant(36.77,48.71)
 group='Street'
 for x,y in [(39.14,41.77),(39.09,61.88),(39.09,81.93),(53.28,41.58),(53.24,61.18),(54.25,-14.02),(75.85,-18.14),(104.65,-18.16)]:
  lamp(x,y)
 for x,y in treewells:
  for j in [-1,1]:
   for i in range(19):
    u=x+(i-9)*.079
    at(u,y+.492*j);box(gray,0,0,.003,.026,.52,.012)
def planting():
 global group
 group='Trees Planting'
 for x,y,h in gold+retained:tree(x,y,h)
 for x,y in treewells:tree(x,y,6.2 if y<80 else 5.2)
 for x,y in parking:tree(x,y,7.50 if y>60 else 5.78,-1)
 for x,y in grove:tree(x,y,U(3.47,4.64))
 group='Grass Planting'
 def drift(x,y,w,d,step,size,green=False):
  for u in np.arange(x,x+w,step):
   for v in np.arange(y,y+d,step):
    X=u+U(-.14,.14);Y=v+U(-.14,.14)
    if any((X-i)**2+(Y-j)**2<r*r for i,j,r in [(16.8,2.54,1.39),(34.64,3.66,.98),(32.43,10.16,.96)]):continue
    grass(X,Y,grade(X,Y),U(.83,1.14)*size,green,31)
 drift(91.96,2.26,2.82,39.28,.62,1.83)
 drift(86.35,27.16,.7,4.8,.53,1.18)
 drift(1.71,2.31,25.77,2.13,.68,1.81)
 drift(1.58,5.27,.53,7.11,.69,1.51)
 drift(29.93,6.27,4.84,1.81,.61,1.68)
 drift(34.06,8.89,.54,7.43,.66,.87,True)
 drift(34.88,8.77,.34,7.59,.69,.74,True)
 drift(9,12.25,5.83,1.37,.67,1.57)
 for r in [7.43,8.19,8.91]:
  for a in np.linspace(.24,2.78,30):
   x,y=35.66+r*cos(a),-31.94+r*sin(a)
   grass(x,y,grade(x,y),U(1.52,2.24),False,30)
def generate():
 change=surface_build()
 furnishings();planting()
 adds=additions
 for (_,k),vals in verts.items():
  name='Rock / '+k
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
