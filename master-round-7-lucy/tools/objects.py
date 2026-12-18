"""Fixture primitives adapted from Carr. Local metre coordinates."""
from sitebuild import *
from math import sin,cos,pi,sqrt
from random import Random


rng=Random(4153);U=rng.uniform
verts=defaultdict(list);log=[];tag='Lucy'
def set_host(g):
 global surface
 surface=g
def grade(x,y):
 h=surface.sample([x,y])[0] if area.covers(sh.Point(x,y)) else ground().sample([x,y])[0]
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
  limb(q,a,U(.32,.82)+.35*f,h*(.313-.156*f)*U(.78,1.12),rad*.64,3)
  p=q
 limb(p,1.09,1.36,h*.177,h*.006,3)
 if forks:limb([0.,0.,-.045],1.7,1.27,h*.35,h*.014,4)
def umbrella(x,y):
 cafe(x,y,np.arange(4)*pi/2+.55)
 at(x,y,label='umbrella')
 disc(iron,0,0,-.015,.031,2.69)
 disc(gray,0,0,.01,.22,.04)
 disc(iron,0,0,2.645,.062,.067)
 for i in range(8):
  a,b=i*pi/4,(i+1)*pi/4
  def p(t,r,z):return (cos(t)*r,sin(t)*r,z)
  c='a52137' if i%2 else 'b9263e'
  face(c,p(a,.05,2.66),p(a,1.16,2.28),p(b,1.16,2.28),p(b,.05,2.66))
  face('8d1b31',p(a,1.16,2.28),p(a,1.16,2.19),p(b,1.16,2.19),p(b,1.16,2.28))
  stroke(gray,[(0,0,1.94),p(a,.65,2.42),p(a,1.16,2.265)],.013)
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
 stroke(iron,pts,.022)
 for u in [-1.52,1.516]:disc(gray,u,0,-.016,.087,.04)
def edging(coords,w,h,cap):
 # Individual cap joints run tangent to the curve. Top follows the hillside.
 for p,q in zip(coords[:-1],coords[1:]):
  x,y=(p+q)/2;u,v=q-p;l=np.hypot(u,v)
  z=grade(x,y);at(x,y,z,np.arctan2(v,u))
  box('794d39',0,0,-.13,l+.012,w,h+.075)
  count=max(1,round(l/.136)) if cap=='8c604b' else 1
  for j in range(count):
   box(cap,(j+.5)*l/count-l/2,0,h-.056,l/count-.005,w+.044,.056)
  if cap=='8c604b':
   for v in (-1,1):
    for height in (.066,.134,.202):
     box('ac8775',0,v*w/2,height,l,.005,.005)
def furnishings():
 global group
 group='Tables'
 for x,y in [(-7.62,-11.08),(-3.9,-11.94),(-.22,-11.1),(2.77,-9.18),(5.03,-6.36)]:umbrella(x,y)
 group='Edges'
 # Brick garden seat and returns above the lowered passage, photo 1033.
 edging(terrace,.26,.32,'8c604b')
 for x in [-2.24,12.53]:
  edging(np.array([[x,lowedge(x)],[x,-27.64]]),.23,.32,'8c604b')
 edging(arc(C,11.29,233,343,42),.29,.40,'a18975')
 edging(arc(C,14.98,51,129,39),.26,.26,'cdbfaf')
 for poly in [island,pocket]:
  edging(sh.get_coordinates(poly.segmentize(.83).exterior),.14,.109,'aca090')
 group='Street details'
 bin_at(-35.76,13.78);bin_at(-27.9,25.94);bin_at(29.63,-1.08)
 rack(-34.42,21.08,0);rack(26.46,-40.19,pi/2);bin_at(25.27,-43.62)
 # Red box against the brick return, profile visible in 1036.
 at(85.21,-56.84,a=pi/2,label='red box')
 box('9e2233',0,0,-.02,.58,.49,.985)
 box('b3263e',0,0,.96,.60,.51,.064)
 box('352b2a',0,.25,.72,.43,.021,.11);box('c9bbbb',0,.25,.42,.27,.018,.17)
def planting():
 global group
 group='Deciduous Planting'
 for xyh in [(-25,20.83,6.3),(-8.15,5.36,10.4),(.05,5.4,8.8),(2.1,-21.75,9.3),(9,-20.2,7.2),(15.35,-17.55,8.35),(35.9,-21.82,7.25),(76,-56,8.4),(11.64,19.7,6.42)]:
  tree(*xyh)
 group='Ground Planting'
 for x,y,r,d in [(-26.1,6.3,4,5),(12.96,18,2.95,4),(-23.8,20,1.43,1.47),(35.8,-21,3.7,3.5),(-2.8,5.83,2.5,1.02)]:
  for _ in range(int(r*d*2.6)):
   a=U(0,2*pi);s=sqrt(U(0,1));X=x+cos(a)*s*r;Y=y+sin(a)*s*d
   if surface.sample([X,Y])[1]=='Beds':grass(X,Y,grade(X,Y),U(.52,1.14),rng.random()<.52,24)
 rows=[]
 def plant(k,x,y,h,r):
  z,name=surface.sample([x,y])
  if name not in ('Turf','Beds'):return
  rows.append([k,x,y,z,h,r])
 for x,y,h,r in [(-14.3,18.7,12,3.6),(-9.45,17.74,13.1,4.24),(-4.91,19.43,13.95,4.65),(.37,18.8,14.3,4.5),(5.51,19.26,11.9,3.71),(18.94,6.46,11.1,3.35),(18.57,-10.02,10.9,3.7),(-14.21,-21,9.4,3.21)]:
  plant('pine',x,y,h,r)
 for x,y,m,n,step in [(-20.8,1.2,2,5,1.07),(-15.6,15.96,19,3,1.25),(16.7,2.56,4,8,1.19),(15.8,-12.1,5,4,1.22),(74.8,-60.6,6,5,.91),(-29,19.8,2,2,1.08)]:
  for i in range(m):
   for j in range(n):
    X=x+i*step+U(-.12,.12);Y=y+j*step+U(-.12,.12)
    if x>70 and not island.buffer(-.64).contains(Point(X,Y)):continue
    if x==16.7 and Y>X-4.9:continue
    plant('hedge',X,Y,U(.75,1.25),step*.69)
 # Pine needles and low shrubs visible behind the curved brick seat, 1032–33.
 plant('pine',-10.73,-23.03,10.21,3.45)
 for x,y,r in [(-20,-25.36,2.52),(-8.1,-24.65,2.04),(-.83,-24.67,1.35),(6.15,-24.35,1.36),(15.9,-25.1,1.9)]:
  for j in range(11):
   t=j*2.4;X=x+cos(t)*r*U(.21,1);Y=y+sin(t)*U(.32,1.08)
   if Y>lowedge(X)+1.04 and surface.sample([X,Y])[1]=='Beds':
    plant('shrub',X,Y,U(.65,1.16),U(.54,.87))
  for j in range(9):
   X=x+U(-r,r);Y=y+U(-1.24,.94)
   if surface.sample([X,Y])[1]=='Beds':grass(X,Y,grade(X,Y),U(.5,.9),j%4==0,19)
 Path('build/plants.json').write_text(json.dumps(rows))
 with open('assets/planting.csv','w') as f:
  w=csv.writer(f);w.writerow(['type','U','V','base_H','est_height','est_radius','E','N']);w.writerows([*row,*en(row[1:3])] for row in rows)
def generate():
 change,g=surface_build()
 set_host(g);furnishings();planting()
 adds=additions
 for (_,k),vals in verts.items():
  name='Lucy / '+k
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
if __name__=='__main__':
 surface_build=surface
 generate()
