from ground import *
from math import sin,cos,pi,sqrt
from random import Random
rng=Random(4160);U=rng.uniform
# Interpolate only the clipped site mesh for placements.
layers=json.loads(Path('build/ground.json').read_text())
tri=[]
for name,a in layers.items():
 p=np.fromfile(D/a['POSITION'],'<f').reshape(-1,3).astype(float)
 ix=np.fromfile(D/a['indices'],'<u4').reshape(-1,3)
 tri.append(p[ix])
tri=np.vstack(tri);tree=sh.STRtree(sh.polygons(tri[:,:,[0,2]]))
def grade(x,y):
 q=xz(tag,[x,y]);hit=tree.query(sh.Point(q),predicate='intersects')
 assert len(hit),(tag,x,y)
 t=tri[hit[0]]
 return 35+np.linalg.solve(np.c_[t[:,[0,2]],np.ones(3)].T,[*q,1])@t[:,1]
verts=defaultdict(list);log=[]
def at(x,y,z=None,a=0,label=None):
 global origin,rot
 if z is None:z=grade(x,y)
 origin=np.array([x,y,z]);rot=np.array([[cos(a),sin(a),0],[-sin(a),cos(a),0],[0,0,1]])
 if label:
  X,Z=xz(tag,[x,y]);log.append([tag,label,*np.round([X+155235,187849-Z,z,x,y],5)])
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
def chair(x,y,z,a):
 at(x,y,z,a,'patio chair')
 for u in [-.21,.21]:
  for v in [-.19,.19]:box(gray,u,v,0,.041,.041,.43)
  box(gray,u,.19,.39,.041,.035,.47);box(gray,u,0,.38,.04,.43,.055)
 for j in range(3):box(red,0,(j-1)*.14,.433,.456,.134,.036)
 for j in range(2):box(red,0,.189,.584+j*.136,.385,.034,.13)
 box(gray,0,0,.23,.43,.027,.035)
def cafe(x,y,z):
 at(x,y,z,0,'round table')
 for a in [0,pi/2]:tube(gray,(-.38*cos(a),-.38*sin(a),.03),(.38*cos(a),.38*sin(a),.03),.032,n=5)
 disc(gray,0,0,.025,.065,.68);disc(gray,0,0,.697,.49,.043,n=32)
 disc('878f92',0,0,.74,.464,.009,n=32)
 for k in range(-3,4):box(gray,0,k*.113,.749,2*sqrt(.45**2-(k*.113)**2),.006,.001)
def picnic(x,y,z):
 at(x,y,z,0,'picnic table')
 for j in range(4):box('adb4b8',0,(j-1.5)*.18,.737,1.64,.173,.057)
 for i in [-.58,.58]:
  for k in [-1,1]:
   tube(gray,(i,.32*k,.044),(i,-.24*k,.72),.068,n=4)
   box(gray,i,.60*k,0,.06,.06,.43)
  box(gray,i,0,.27,.07,1.29,.062)
 for j in [-1,0,1]:box(red,0,.603+.117*j,.42,1.62,.111,.043)
 for u in [-.39,.39]:chair(x+u,y-.63,z,pi)
def wall(x,y,w,d,top,base,axis=0):
 # Coursed split-face wall with independent coping tiles
 at(x,y,base,axis)
 box('998b79',0,0,0,w-.012,d-.012,top-base-.073)
 count=math.ceil(w/.50);h=(top-base-.076)/round((top-base-.076)/.215)
 for j in range(round((top-base-.076)/h)):
  for i in range(count):
   box(rng.choice(['c7b7a4','bda991','c8b9ac','c8b39e']),w*((i+.5)/count-.5),0,h*j,w/count-.009,d,h-.009)
 count=math.ceil(w/.78)
 for i in range(count):box(tan,w*((i+.5)/count-.5),0,top-base-.075,w/count-.006,d+.048,.075)
tag='patio';group='Terrace'
z=35.26;low=z-3*.15
at(0,0,0);box('615e55',0,2.76,34.47,7.08,5.72,low-34.476)
for j in range(6):
 for i in range(12):
  box(rng.choice(['677077','727778','777c7c','6a7071','606a70']),-3.54+(i+.5)*.59,1.8+(j+.5)*.63,low-.015,.584,.625,.015)
for i in range(4):box('c7bfb2',(i-1.5)*1.77,.85,low-.02,1.768,1.9,.47)
wall(0,1.96,3.26,.25,35.82,low-.08)
for s in [-1,1]:
 wall(s*3.39,2.60,5.40,.30,35.53,34.55,pi/2)
 at(s*2.435,0,0)
 for j in range(2):box('beb8af',0,1.96+.32*j,low-.01,1.61,.32,.31-.15*j)
 for j in range(3):box('77716a',0,1.75+.32*j,z-.15*j,1.60,.088,.004)
wall(0,5.46,7.08,.32,35.53,34.52)
group='Seating'
for x in [-.78,.78]:
 cafe(x,.94,z)
 for k in [-1,1]:chair(x+k*.56,.94,z,-k*pi/2)
for x in [-.99,.99]:picnic(x,3.86,low)
for x in [-2.66,2.66]:
 chair(x,4.56,low,0);chair(x,3.56,low,pi)
# Faceted layered grasses, evergreen shrubs, concrete pots and public furnishings
def grass(x,y,z,size=1,green=False,count=42):
 at(x,y,z)
 for j in range(count):
  a=U(0,2*pi);u,v=cos(a),sin(a);r=U(.01,.15)*size;W=U(.011,.028)*size
  h=U(.28,.76)*size;d=U(.13,.46)*size
  c=rng.choice(['6c8040','9bad54','51652c','77964c'] if green else ['c79754','a37a40','dcc081','bea068','e1bc77'])
  def pt(length,width,H):return (u*length-v*width,v*length+u*width,H)
  l=pt(r,-W,-.035);b=pt(r,W,-.035);m=pt(r+d*.39,-W*.65,h*.68);n=pt(r+d*.39,W*.65,h*.68)
  face(c,l,b,n,m);face(c,m,n,pt(r+d,0,h))
def shrub(x,y,z,r):
 at(x,y,z)
 for i in range(9):
  a=i*2.40;d=r*sqrt(i/10);w=U(.46,.71)*r
  u,v=d*cos(a),d*sin(a);h=U(.78,1.18)*r-d*.36
  c=rng.choice(['455e2e','506631','374e2a','3e562b','596f38','657947'])
  disc(c,u,v,-.064,w*.7,h*.72+.064,w,6);disc(c,u,v,h*.72,w,h*.41,w*.54,6)
def pot(x,y):
 z=grade(x,y);at(x,y,z,0,'planter')
 disc('8b8378',0,0,-.035,.24,.10,.26);disc('a99e8f',0,0,.065,.26,.49,.386)
 disc('beb2a1',0,0,.54,.401,.066);disc('483831',0,0,.606,.35,.01)
 grass(x,y,z+.61,.74,True)
def bench(x,y,a=0):
 z=grade(x,y);at(x,y,z,a,'bench')
 for j in range(22):
  u=(j-10.5)*.081
  box(iron,u,0,.43,.055,.47,.037)
  tube(iron,(u,-.213,.442),(u,-.30,.874),.031,n=4)
 for sign in [-1,1]:
  u=sign*.705
  for v in [-.16,.16]:
   w=grade(x+u*cos(a)-v*sin(a),y+u*sin(a)+v*cos(a))-z
   box(iron,u,v,w-.014,.04,.05,.45-w);box(gray,u,v,w-.006,.09,.11,.019)
  box(iron,u,0,.39,.046,.50,.046)
  tube(iron,(u,.19,.455),(u,.19,.642),.023);tube(iron,(u,.19,.642),(u,-.244,.642),.023)
 for v,h in [(-.291,.85),(-.215,.43),(.206,.41)]:box(iron,0,v,h,1.79,.04,.04)
def rack(x,y,a):
 at(x,y,grade(x,y),a,'bike rack')
 p=[(-.87,0,-.045)]
 for i in range(49):
  u=-.87+1.74*i/48;h=.495-.25*cos(i*pi/8)
  p.append((u,0,h))
 p.append((.87,0,-.045))
 for A,B in zip(p,p[1:]):tube(iron,A,B,.029)
 for l in [-.87,.87]:disc(iron,l,0,-.01,.072,.03)
def lamp(x,y):
 at(x,y,grade(x,y),0,'pole light')
 for r,h,z in [(.166,.10,-.034),(.119,.35,.058),(.08,.105,.40),(.054,3.39,.48),(.19,.046,3.86),(.22,.035,4.215)]:disc(iron,0,0,z,r,h)
 disc('e0d8bd',0,0,3.90,.138,.315,.174);disc(iron,0,0,4.25,.26,.085,.055)
 for i in [-1,1]:box(iron,i*.153,0,3.9,.023,.024,.32)
 for h in [2.38,3.29]:box(iron,.256,0,h,.62,.031,.03)
 box('b31530',.32,0,2.39,.42,.025,.89)
 # Compact white lettering on the pole pennant
 for i,row in enumerate(('1111100','0110110','0110110','0111100','0110110','0110110','1110011')):
  for j,b in enumerate(row):
   if b=='1':box('f4ebe5',.32+(j-3)*.04,0,3.005-.043*i,.040,.028,.043)
 # small white stripe at hem
 box('ecdac8',.32,0,2.46,.418,.029,.018)
def bed(x,y,w,d,n,kind):
 global group
 group='Planting'
 for i in range(n):
  u=x+U(-.5,.5)*w;v=y+U(-.5,.5)*d
  if kind=='hedge':
   shrub(u,v,grade(u,v),U(.32,.52))
   grass(u,v,grade(u,v),U(.68,.95),True,32)
  else:grass(u,v,grade(u,v),U(.82,1.33),kind=='green',28)
for tag in ['club','dining']:
 group='Furnishings'
 if tag=='club':
  bench(3.06,5.38,pi/2);pot(2.86,1.08);rack(-3.04,4.43,pi/2)
  for s in [-1,1]:bed(s*4.64,3.83,1.17,4.97,38,'gold')
 else:
  for s in [-1,1]:
   group='Furnishings';pot(s*2.72,1.08);rack(s*3.34,8.17,pi/2)
   bed(s*3.78,4.56,.77,3.79,21,'hedge')
tag='beck';group='Furnishings'
for y in [7.04,9.82,12.64]:bench(-4.04,y,-pi/2)
lamp(-4.24,5.38);pot(2.6,6.85);pot(3.29,2.18);pot(-3.39,2.18)
bed(3.75,10.88,1.37,5.43,75,'gold');bed(-5.5,11,.92,5.1,52,'gold')
tag='carr';group='Furnishings'
lamp(-7.02,1.73)
# The arcade flags in the building already carry the bench and return station elevations.
def arcade_obj(x,y,z):
 at(x,y,z,0,'return box')
 box('982738',0,0,0,.83,.71,1.32);box('79233b',0,0,1.32,.92,.8,.073)
 box(iron,0,.362,1.04,.51,.035,.113);box('decac2',0,.367,.62,.36,.023,.04)
arcade_obj(2.94,-1.82,35.65)
bed(-5.15,3.99,3.30,1.72,31,'green')
# Bench feet sit directly on the modeled covered slab.
orig_grade=grade
def grade(x,y):return 35.65 if y<-.10 else orig_grade(x,y)
bench(-6.6,-1.29);bench(-4.18,-1.29)
with open('assets/placements.csv','w') as f:
 w=csv.writer(f);w.writerow(['site','item','E','N','base_H','local_right','local_out']);w.writerows(log)
from functools import lru_cache
@lru_cache(None)
def rgb(c):
 a=np.array(list(bytes.fromhex(c)))/255
 return np.where(a<.04045,a/12.92,((a+.055)/1.055)**2.4)
report={}
for (tag,k),vals in verts.items():
 key='Site7 / '+tag+' '+k
 p=np.stack([v for c,v in vals]);col=np.stack([rgb(c) for c,v in vals])
 q=xz(tag,p[:,:,:2]);v=np.stack([q[:,:,0],p[:,:,2]-35,q[:,:,1]],axis=-1)[:,::-1,:].astype('f')
 normals=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]);a=np.linalg.norm(normals,axis=1)
 assert min(a)>1e-10
 nv=np.repeat(normals/a[:,None],3,axis=0)
 report[key]=emit(key,dict(POSITION=v,NORMAL=nv,COLOR_0=np.repeat(col,3,axis=0),indices=np.arange(len(v)*3)))|dict(material=k)
 print(key,len(v))
Path('build/props.json').write_text(json.dumps(report))
