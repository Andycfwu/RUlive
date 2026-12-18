from siteheight import *
from math import sin,cos,pi,sqrt
from random import Random
rng=Random(955);U=rng.uniform
ground=staged()
grade=ground
tag='grounds'
verts=defaultdict(list);log=[]
def at(x,y,z=None,a=0,label=None):
 global origin,rot
 if z is None:z=grade(x,y)
 origin=np.array([x,y,z]);rot=np.array([[cos(a),sin(a),0],[-sin(a),cos(a),0],[0,0,1]])
 if label:
  log.append([tag,label,*np.round([x+155000,y+187000,z],5)])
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
def grass(x,y,z,size=1,green=False,count=42):
 at(x,y,z)
 for j in range(count):
  a=U(0,2*pi);u,v=cos(a),sin(a);r=U(.01,.15)*size;W=U(.011,.028)*size
  h=U(.28,.76)*size;d=U(.13,.46)*size
  c=rng.choice(['6c8040','9bad54','51652c','77964c'] if green else ['c79754','a37a40','dcc081','bea068','e1bc77'])
  def pt(length,width,H):return (u*length-v*width,v*length+u*width,H)
  l=pt(r,-W,-.035);b=pt(r,W,-.035);m=pt(r+d*.39,-W*.65,h*.68);n=pt(r+d*.39,W*.65,h*.68)
  face(c,l,b,n,m);face(c,m,n,pt(r+d,0,h))
def lamp(x,y):
 at(x,y,grade(x,y),0,'pole light')
 for r,h,z in [(.166,.10,-.034),(.119,.35,.058),(.08,.105,.40),(.054,3.39,.48),(.19,.046,3.86),(.44,.035,4.215)]:disc(iron,0,0,z,r,h)
 disc('e0d8bd',0,0,3.90,.138,.315,.174);disc(iron,0,0,4.25,.44,.066,.12)
 for i in [-1,1]:box(iron,i*.153,0,3.9,.023,.024,.32)
 for h in [2.38,3.29]:box(iron,.256,0,h,.62,.031,.03)
 box('b31530',.32,0,2.39,.42,.025,.89)
 # Compact white lettering on the pole pennant
 for i,row in enumerate(('1111100','0110110','0110110','0111100','0110110','0110110','1110011')):
  for j,b in enumerate(row):
   if b=='1':box('f4ebe5',.32+(j-3)*.04,0,3.005-.043*i,.040,.028,.043)
 # small white stripe at hem
 box('ecdac8',.32,0,2.46,.418,.029,.018)
tag='Bowl';group='Masonry'
at(0,0,0)
def block(c,p,q,r,s,z,h):
 # CCW plan
 bottom=[(*a,z) for a in [p,q,r,s]]
 top=[(x,y,h) for x,y,_ in bottom]
 face(c,*top);face(c,*bottom[::-1])
 for i in range(4):face(c,bottom[i-1],bottom[i],top[i],top[i-1])
def wedge(c,a,b,rin,rout,z,h):
 block(c,C+unit(a)*rin,C+unit(a)*rout,C+unit(b)*rout,C+unit(b)*rin,z,h)
stones=['a7a095','acaaa1','9d988f','98958d','b1ada3','a6a6a0']
caps=['c1b9aa','c2bdb4','b6b1a8','bdbbb1']
# Solid staggered faces and separately jointed coping courses.
for j,(radius,H,lo,hi) in enumerate([(13.88,36.505,-85.7,54),(14.32,36.17,-84,54),(14.76,35.835,-81,52),(15.20,35.50,-66,38)]):
 inner=12.995 if j==0 else radius-.47
 count=int(np.radians(hi-lo)*radius/.89)
 for i in range(count):
  a=lo+(hi-lo)*i/count;b=a+(hi-lo)/count
  wedge('655f57',a,b,inner+.015,radius-.021,34.79,H-.062)
  wedge(rng.choice(stones),a+.018,b-.018,inner,radius,34.82,H-.071)
  wedge(rng.choice(caps),a+.012,b-.012,inner-.012,radius+.035,H-.076,H)
  wedge('79776e',a+.008,b-.008,radius-.035,radius+.006,H-.098,H-.075)
# Tapered return follows the north walk.
for j in range(3):
 d=unit(144);v=unit(54);o=C+v*(13.88+j*.44)
 for i in range(12-j*4):
  z=36.505-j*.335;u=o+i*.74*d
  if ground.hit(u)[0]>z:break
  for r,l,h,cl in [(0,34.90,z-.064,rng.choice(stones)),(.02,z-.064,z,rng.choice(caps))]:
   block(cl,u-v*.447,u+r*v,u+r*v+d*.735,u-v*.447+d*.735,l,h)
group='Furnishings'
# The access cover and two small fittings are approximated from the outdoor view.
for x,y,r,h in [(0,0,.49,.83),(1.72,-.95,.14,.46),(-1.61,1.17,.14,.46)]:
 q=local(cover,-36,x,y);z=ground(*q)
 at(*q,z,0,'pedestal' if x else 'cover')
 disc('536755',0,0,-.14,r*1.05,h+.1)
 if x==0:
  disc('8d9699',0,0,h-.21,r,.22);disc('c1c5be',0,0,h,.59,.08,.40)
 else:disc('62705c',0,0,h-.05,r*1.3,.11)
group='Planting'
for i in range(275):
 a=U(-3.1,3.1);b=U(-3.36,3.36)
 if abs(a)<2.35 and abs(b)<2.71:continue
 u,v=local(cover,-36,a,b);at(u,v,ground(u,v),U(0,pi))
 w=U(.075,.21);disc(rng.choice(stones),0,0,-.065,w,.08+w*.4,w*.58,5)
def tuft(x,y,k,green=False,n=17):
 grass(x,y,ground(x,y),k,green,n)
for i in range(460):
 q=C+unit(U(-89,109))*U(3,12.6)
 if ground.hit(q)[1].endswith('Soil'):tuft(*q,U(.19,.61),i%5==0,9)
tag='Green';group='Planting'
def clusters(points,w,count,h=1):
 for i in range(count):
  k=rng.randrange(len(points)-1);t=U(0,1)
  q=(1-t)*np.array(points[k])+t*np.array(points[k+1])+[U(-w,w),U(-w,w)]
  if ground.hit(q)[1].endswith(('Soil','Lawns','lawns')):
   tuft(*q,U(.62,1.18)*h,i%7==0)
clusters([(206,604),(211,602),(216,602),(224,614),(231,620),(236,623)],1.37,238,1.35)
clusters([(195,613.3),(210,615.6),(222,617.8),(233,620.5)],1.0,172,1.22)
clusters([(222,626),(226,626),(229,626)],.78,35,1.1)
clusters([(282,610),(288,607),(294,603),(298,602)],1.24,58,.8)
clusters([(262,647.5),(268,655),(274,664)],.7,55,.63)
def tree(x,y,h,seed):
 # Open crowns for the field photos taken in December.
 R=Random(seed);z=ground(x,y)
 at(x,y,z,0,'deciduous tree');c='64574b'
 disc('564335',0,0,-.13,.87,.14,.76,14)
 stem=[0,0,h*.29];tube(c,[0,0,-.09],stem,h*.016,h*.011,8)
 def branch(p,a,v,length,r,depth):
  q=p+np.array([cos(a)*cos(v),sin(a)*cos(v),sin(v)])*length
  tube(c,p,q,r,r*.57,5)
  if depth:
   for side in [-1,1]:
    branch(q,a+side*R.uniform(.25,1.16),np.clip(v+R.uniform(-.42,.41),.15,1.48),length*R.uniform(.54,.84),r*.59,depth-1)
  elif seed%3==0:
   for j in range(4):
    v=q+np.array([R.uniform(-.27,.27),R.uniform(-.21,.21),R.uniform(-.16,.16)])
    face(R.choice(['ba733c','984c27','c69044','997441']),v,v+[.14,.12,.025],v+[-.04,.18,.09])
 for j in range(6):branch(stem,j*2.4,.68+.13*j,h*.246,h*.009,3)
for j,q in enumerate([(253.3,658.6),(265.6,675.7),(278,691.6),(216.0,681.4),(226.2,673.7),(237.2,665.8),(283.8,609.3),(292.2,605.3),(299.5,602.8),(243,619.3),(206.7,606.3)]):
 if ground.hit(q)[1].endswith(('Lawns','Soil','lawns')):tree(*q,U(6.3,9.2),j)
group='Lights'
# Snap provisional stations to the planted verge, keeping walking surface open.
for x,y in [(255.6,628.9),(253,642.2),(260.7,664.4),(273.3,681.5),(286,699),(229,669.4),(212,681.8),(196.8,693.2),(181.3,704.3),(224.5,624.1),(208.8,621.2),(191.5,618.1),(237,620.3),(224.8,605.1),(205.2,600.3),(284.7,614.5),(295,602),(301,591),(271.5,574.7)]:
 opts=[]
 for dx in np.arange(-2.4,2.5,.3):
  for dy in np.arange(-2.4,2.5,.3):
   q=np.round([x+dx,y+dy],3)
   if ground.hit(q)[1].endswith(('Lawns','lawns','Soil','Lawn')):opts.append((dx**2+dy**2,q))
 for _,q in sorted(opts,key=lambda t:t[0]):
  if all(ground.hit(q+.23*unit(a))[1].endswith(('Lawns','lawns','Soil','Lawn')) for a in [0,90,180,270]):
   lamp(*q);break
tag='Court';group='Furnishings'
def bin(x,y):
 at(x,y,ground(x,y),0,'litter bin')
 disc('23272a',0,0,-.044,.269,.886,n=16)
 for t in range(16):
  a=t*pi/8;disc('384046',.277*cos(a),.277*sin(a),.03,.016,.76,n=5)
 for z in [.07,.74,.83]:disc(iron,0,0,z,.306,.047)
 disc('111617',0,0,.87,.204,.009)
bin(254.65,639.6);bin(256.55,628.6)
# Gathered plaza tables on the paved south frontage.
for x,y in [(309,598.6),(311.6,599.6),(314.2,600.6),(305.6,594.1),(308.35,595.15),(311.1,596.2)]:
 if ground.hit([x,y])[1].endswith('plazas'):
  z=ground(x,y);cafe(x,y,z)
  for j in range(3):
   a=2*pi*j/3+.28;u=x+.65*cos(a);v=y+.65*sin(a)
   chair(u,v,ground(u,v),a-pi/2)
tag='Diner';group='Furnishings'
white='d5d1c6';steel='999d9a'
def station(x,y,name):
 q=north([x,y]);at(*q,ground(*q),-A,name)
# Diner row, with folded red shades and tubular slat chairs.
for cy in [-126.45,-121.8,-117.5,-112.75]:
 station(-105.86,cy,'cafe table')
 disc(steel,0,0,-.024,.25,.069);disc(white,0,0,.03,.055,.7)
 for i in range(9):box(white,0,(i-4)*.101,.711,.94,.096,.039)
 disc(iron,0,0,.744,.022,2.03)
 disc('981c32',0,0,1.03,.238,1.27,.136,12);disc('ba1732',0,0,2.29,.141,.37,.044,12)
 disc('641429',0,0,1.87,.185,.065,.18)
 for j in range(8):
  a=j*pi/4;tube(red,(.23*cos(a),.23*sin(a),1.015),(.141*cos(a),.141*sin(a),2.28),.022,.013,5)
 for u in [-1,1]:
  for v in [-1,1]:
   q=north([-105.86+u*.25,cy+.83*v]);at(*q,ground(*q),-A+(pi if v<0 else 0),'cafe chair')
   for i in range(5):
    box(white,0,.217,.52+.082*i,.42,.026,.055)
    box(white,0,(i-2)*.086,.421,.42,.079,.025)
   for w in [-.19,.19]:
    tube(white,(w,.204,-.018),(w,-.20,.438),.017,n=5);tube(white,(w,-.207,-.018),(w,.212,.458),.017,n=5)
    tube(white,(w,.212,.42),(w,.212,.89),.016,n=5)
 for off in [-.77,.77]:
  station(-104.4,cy+off,'rectangular planter')
  box('c6c1ab',0,0,-.06,.60,1.41,.62)
  box('544239',0,0,.56,.505,1.32,.012)
  x,y,_=origin;group='Planting'
  grass(x,y,ground(x,y)+.56,.52,True,45);group='Furnishings'
# Sunshade and seat edge adjacent to the plaza green. The step dimensions are estimates.
tag='Shade';group='Shelter'
# Project the walk onto an upper brick run and a lower landing.
station(-98.78,-136.98,None)
for k in range(3):
 y=.174+k*.347;z=35.66-k*.163
 box('afa493',0,y,35.06-origin[2],8.70,.348,z-35.06)
 box('c9bcab',0,y+.14,z-origin[2],8.69,.063,.004)
for x in [-4.14,.01,4.14]:
 for y,z in [(-.31,35.66),(.11,35.66),(1.18,35.16),(1.54,35.16)]:
  tube(steel,(x,y,z-origin[2]-.05),(x,y,z-origin[2]+.928),.026,n=10)
 for y1,z1,y2,z2 in [(-.31,35.66,.11,35.66),(.11,35.66,1.18,35.16),(1.18,35.16,1.54,35.16)]:
  tube('babdbb',(x,y1,z1-origin[2]+.928),(x,y2,z2-origin[2]+.928),.033,n=10)

for x in [-102.4,-95.2]:
 for y in [-137.07,-132.65]:
  station(x,y,'shade post')
  disc(steel,0,0,-.07,.17,38.9-origin[2]);disc('797d7c',0,0,-.065,.203,.19)
station(-98.8,-134.675,None)
h=38.77-origin[2]
for y in [-2.395,2.025]:box('888983',0,y,h,8.84,.17,.206)
for x in np.linspace(-4.24,4.24,6):box(steel,x,0,h+.196,.116,6.12,.096)
for y in np.linspace(-2.96,2.96,34):box('adaeab',0,y,h+.29,8.96,.074,.114)
for j in range(10):
 station(-102.4+j*.787,-132.23,None)
 box('b3aa97',0,0,-.14,.787,.48,35.58-origin[2])
 box('c4bdaf',0,0,35.57-origin[2],.779,.513,.074)
group='Planting'
for i in range(100):
 u=north([U(-85.9,-83.8),U(-130.3,-103.1)]);tuft(*u,U(.45,1.10),i%3==0)
for i in range(132):
 q=north([U(-101.86,-101.22),U(-128.4,-110.6)])
 tuft(*q,U(.47,.92),i%3==0,13)
tag='Diner'
for x,y in diner_trees:
 for j in range(30):
  a=U(0,2*pi);r=U(.26,.71)
  u=north([x+r*cos(a),y+r*sin(a)*1.48])
  if ground.hit(u)[1]=='Commons / Soil':tuft(*u,U(.35,.72),True,13)
with open('assets/placements.csv','w') as f:
 w=csv.writer(f);w.writerow(['area','item','E','N','base_H']);w.writerows(log)
from functools import lru_cache
@lru_cache(None)
def rgb(c):
 a=np.array(list(bytes.fromhex(c)))/255
 return np.where(a<.04045,a/12.92,((a+.055)/1.055)**2.4)
report={}
for (tag,k),vals in verts.items():
 key='Commons / '+tag+' '+k
 p=np.stack([v for c,v in vals]);col=np.stack([rgb(c) for c,v in vals])
 v=xyz(p).astype('f')
 normals=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]);a=np.linalg.norm(normals,axis=1)
 assert min(a)>1e-10
 nv=np.repeat(normals/a[:,None],3,axis=0)
 report[key]=emit(key,dict(POSITION=v,NORMAL=nv,COLOR_0=np.repeat(col,3,axis=0),indices=np.arange(len(v)*3)))|dict(material=k)
 print(key,len(v))
Path('build/props.json').write_text(json.dumps(report))
