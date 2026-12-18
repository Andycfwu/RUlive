from paving import *
from math import sin,cos,pi,sqrt
from random import Random
from shapely import affinity
from letters import Pen, TTFont
rng=Random(4147);U=rng.uniform
verts=defaultdict(list);log=[];tag='Carr'
def set_host(g):
 global surface
 surface=g
def grade(x,y):
 if .47<x<W-.47 and -7.10<y<-.181:return float(edge(x))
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
@lru_cache(None)
def rgb(c):
 a=np.array(list(bytes.fromhex(c)))/255
 return np.where(a<.04045,a/12.92,((a+.055)/1.055)**2.4)
white='f1eee3';black='191e22'
@lru_cache(None)
def lettering(text):
 font=TTFont('/System/Library/Fonts/Supplemental/Arial Bold.ttf')
 glyphs=font.getGlyphSet();parts=[];off=0
 for ch in text:
  glyph=glyphs[font.getBestCmap()[ord(ch)]]
  pen=Pen(glyphs);pen.g=Polygon()
  glyph.draw(pen)
  if not pen.g.is_empty:parts.append(affinity.translate(pen.g,off))
  off+=glyph.width+33
 shape=sh.union_all(parts).simplify(7)
 a,b,c,d=shape.bounds
 return [((np.array(sh.orient_polygons(t).exterior.coords)[:3]-[a,b])/[c-a,d-b])-.5 for t in sh.get_parts(sh.constrained_delaunay_triangles(shape))]
def word(txt,x,y,z,w,h,c=white,side=False):
 for tri in lettering(txt):
  face(c,*[(u*w+x,y,v*h+z) if not side else (x,y+v*h,z+u*w) for u,v in tri[::-1]])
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
  at(X,Y,grade(X,Y),angle-pi/2,'arcade chair')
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
def bank():
 # All joinery remains part of the original building. Surface bands and small signs
 # sit on the exterior side. The front mat follows the leading edge of the sill.
 at(10.18,-6.42,35.65,0,'entry mat')
 box('474446',-.32,0,0,2.11,.93,.009)
 for j in range(-14,15):box('373639',-.32+.069*j,0,.009,.015,.90,.001)
 at(10.18,-7.103,35.666,0,'bank markings')
 for i in range(4):
  x=(i-1.5)*.985
  box('89b9bd',x,.015,1.125,.67,.005,.064)
  if i in [2,3]:
   box('dadbd3',x,.015,1.329,.288,.007,.214)
   for j in range(4):box('828986',x,.020,1.464-.025*j,.204-.009*j,.003,.007)
 for x in [-2.606,2.40]:
  box('584647',x,.165,1.338,.329,.035,.449)
  box('e6e3d3',x,.184,1.398,.242,.008,.097)
 box('444147',-3.45,.156,1.268,.628,.025,.374)
 box('d5cfc0',-3.45,.171,1.359,.536,.007,.189)
 # Blue sloped return and smaller red printed-material dispenser. Keep sill access.
 at(6.17,-6.506,label='blue library return')
 blue='245386';blue2='305f93'
 for i in [-1,1]:
  for j in [-1,1]:box(gray,i*.268,j*.276,-.004,.056,.056,.079)
 box(blue,0,0,.074,.71,.768,1.058)
 for j in range(9):
  a,b=j*pi/18,(j+1)*pi/18
  m=(.218+.166*cos(a),1.132+.166*sin(a));n=(.218+.166*cos(b),1.132+.166*sin(b))
  face(blue2,(-.355,*m),(.355,*m),(.355,*n),(-.355,*n))
  for i in [-1,1]:face(blue,(i*.355,.218,1.132),(i*.355,*m),(i*.355,*n))
 box(blue2,0,-.083,1.131,.71,.602,.167)
 box(black,0,.385,.944,.545,.013,.068)
 box(light,0,.393,1.012,.589,.026,.018)
 word('LIBRARY',0,.391,.692,.323,.062)
 at(7.12,-6.511,label='red dispenser')
 box('b92e3c',0,0,-.004,.483,.712,1.151)
 box('ce3542',0,0,1.145,.498,.717,.07)
 box('80212f',0,.36,.492,.41,.022,.54)
 box('efe6d1',0,.375,.551,.33,.007,.424)
 box('9b2633',0,.361,.084,.357,.009,.208)
 for j in range(4):box('e0d3bc',0,.369,.243-j*.032,.276,.006,.012)
 box(white,0,.363,1.095,.324,.012,.04)
def pickup():
 # Long front faces the brick path (local -S). End panel faces the lawn (+D).
 at(13.357,.209,35.65,pi/2,'24/7 pickup lockers')
 box('cbc9bf',0,0,.0003,2.047,.644,.0687)
 # Recessed foot beneath the projecting portion, entirely outside the flags.
 box('bcbab1',.318,0,-.067,1.41,.644,.0673)
 box('8d1829',0,0,.068,2.031,.628,1.961)
 for i in range(4):
  x=(i-1.5)*.507
  cuts=[.068,.313,.588,.826,1.054,1.322,1.538,1.797,2.024] if i!=2 else [.068,.313,.588,.826,1.538,1.797,2.024]
  for a,b in zip(cuts,cuts[1:]):
   box('bd2136' if i%2 else 'c62639',x,.315,a+.006,.499,.015,b-a-.01)
  if i!=2:box('efdfd4',x,.327,.70,.38,.003,.033)
 box(gray,.253,.33,.843,.361,.032,.47);box('242430',.253,.35,1.013,.305,.012,.222)
 word('R',-.533,.33,1.213,.552,.62)
 word('24/7 Pickup Service',1.019,0,1.088,1.40,.133,side=True)
 word('R',1.02,0,1.893,.125,.122,side=True)
 # Thin open canopy and its rear supports
 for i in [-1,1]:
  box('a0a8ab',i*.93,-.30,1.95,.04,.04,.259)
  tube(light,(i*.93,-.30,2.19),(i*.93,.637,2.041),.027)
 lid=[(-1.04,.651,2.054),(1.04,.651,2.054),(1.04,-.34,2.211),(-1.04,-.34,2.211)]
 cap=np.array(lid)+[0,0,.022]
 face('98a5a5',*lid);face('b6bbba',*cap[::-1])
 for i in range(4):face(gray,lid[i],lid[i-1],cap[i-1],cap[i])
 tube(light,(-1.04,.651,2.054),(1.04,.651,2.054),.023)
def seating():
 bench(3.21,-1.122,pi);bench(5.74,-1.107)
 for x,y,a in [(15.78,-5.61,.3),(19.2,-5.78,.14),(22.72,-5.64,.54),(26.32,-5.67,-.12),(30.02,-5.78,.35),(33.07,-5.68,.55),(36.13,-5.72,-.13),(39.81,-5.63,.15)]:
  cafe(x,y,[a,a+pi*.69,a+pi*1.36])
 # The scan includes a low red object at the second pier. Two hinged lids
 # and wheels show up in the Dining-end view. Treat it as movable.
 at(29.55,-.784,label='red wheeled container')
 box('ae2832',0,0,.12,1.12,.622,.811)
 box('d7d2c6',0,0,.931,1.17,.65,.065)
 box('9f222e',-.548,-.377,.372,.04,.372,.61)
 for x in [-.48,.48]:
  for y in [-.256,.256]:tube(black,(x-.043,y,.12),(x+.043,y,.12),.12,n=10)

def oval(c,p,s,n=12,m=7,tilt=0):
 def v(i,j):
  t=2*pi*i/n;u=pi*(j/m-.5)
  x,y,z=s[0]*cos(t)*cos(u),s[1]*sin(t)*cos(u),s[2]*sin(u)
  return np.array(p)+[x*cos(tilt)+z*sin(tilt),y,-x*sin(tilt)+z*cos(tilt)]
 for i in range(n):
  for j in range(m):
   a,b,d,e=v(i,j),v(i+1,j),v(i+1,j+1),v(i,j+1)
   if j:face(c,a,b,d)
   if j+1<m:face(c,a,d,e)
def sculpture():
 # Single-view silhouette study of the seated figure. No scan coverage here.
 at(4.85,5.12,label='seated sculpture study')
 disc('b9b39b',0,0,-.109,1.025,.215,n=48)
 disc('c8c3b0',0,0,.106,1.019,.013,n=48)
 c='46535a';b='364249';k='566267'
 oval(b,(-.27,0,.246),(.57,.37,.14))
 oval(c,(.389,-.084,.232),(.49,.215,.116),tilt=.05)
 # Open armature, jointed limbs, bowed head and a tilted disc at the brow.
 tube(c,(-.578,-.02,.30),(-.555,-.03,1.33),.153,.217,14)
 tube(b,(-.49,.03,1.197),(-.08,.012,1.56),.135,.076,12)
 oval(k,(-.045,.005,1.607),(.168,.157,.219),tilt=-.31)
 oval(b,(.00,.011,1.713),(.314,.24,.044),tilt=-.439)
 oval(c,(-.07,.016,1.75),(.197,.162,.071),tilt=-.42)
 tube(k,(.047,.052,1.66),(.148,.044,1.488),.048,.017)
 for side in [-1,1]:
  y=.184*side
  hip=(-.354,y,.293);knee=(.256+.13*side,y,.86+.083*side);heel=(.105+.189*side,y,.28)
  tube(c,hip,knee,.16,.105,12);oval(k,knee,(.10,.113,.127))
  tube(b,knee,heel,.116,.068,10);tube(c,heel,(heel[0]+.296,y,.215),.094,.124,10)
 oval(c,(-.56,.09,1.29),(.209,.173,.23))
 arm=[(-.56,.16,1.301),(-.724,.285,.886),(-.852,.31,.591)]
 stroke(c,arm,.13,12);tube(b,arm[-1],(-.35,.433,.583),.087,.062,10)
 stroke(k,[(-.35,.433,.583),(-.051,.391,.453),(.113,.35,.255)],.039)
 stroke(c,[(-.54,-.204,1.30),(-.198,-.256,.685),(.094,-.174,1.334)],.068,10)
 oval(k,(.10,-.178,1.352),(.068,.06,.124),tilt=.27)
 for i in range(4):tube(b,(.065+i*.026,-.155,1.385),(.087+i*.037,-.179,1.515-abs(1.6-i)*.021),.012)
 # Plaque on a small angled mount. Its text is unreadable.
 tube(gray,(.273,1.12,-.074),(.273,1.12,.105),.027)
 box('444e53',.273,1.12,.092,.228,.147,.022)
def shrub(x,y,h,dry=False):
 at(x,y,label='pruned shrub' if dry else 'low shrub')
 for j in range(11):
  a=j*2.4;r=U(.2,.54)*h
  u=np.array([cos(a)*r,sin(a)*r,U(.62,.98)*h])
  b=u*[.53,.53,.38]
  tube('644738',[0,0,-.037],b,.019,.014,5)
  for i in [-1,1]:
   q=u+[U(-.1,.1),U(-.09,.09),U(-.08,.08)]
   tube('765440',b,q,.011,.005,4)
   if dry:
    start=b*.41+q*.59
    tube('6c5445',start,start+[cos(a+i)*.19,sin(a+i)*.19,.175],.007,.003,4)
   if not dry or j%4==1:
    for f in [.68,.86,1.]:
     v=q*f;leaf=np.array([U(-.099,.099),U(-.084,.084),U(.021,.087)])
     col=rng.choice(['8d5228','aa5930','716639','60672e'] if dry else ['737633','516530','784528','9b5b28'])
     face(col,v,v+leaf*.44+[-.023,.032,.008],v+leaf,v+leaf*.42+[.021,-.021,.002])
def tree(x,y,h,sign,wide=1):
 # Fine December branches. Constrain growth toward the lawn, clear of the glass.
 at(x,y,label='deciduous tree')
 def limb(p,a,v,length,r,n):
  q=p+np.array([cos(a)*cos(v),sin(a)*cos(v),sin(v)])*length
  q[0]=sign*max(sign*q[0],-.902*wide)
  if x<0 and y<0:q[0]=min(q[0],-1.12-x)
  if x>W:q[0]=max(q[0],W+1.12-x)
  if y>0 and x>0:q[1]=max(q[1],.87-y)
  tube('604f43' if n else '55463c',p,q,r,r*.58,5 if n<2 else 8)
  if n:
   for i in [-1,1]:
    limb(q,a+i*U(.41,1.13),U(.26,1.42),length*U(.53,.80),r*.54,n-1)
 # Irregular forks along a tapered trunk. Two of the stems on the
 # Tillett side start close to the ground in the December photo.
 forks=x<0 and x>-3 and y<0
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
def planting():
 # 1026 shows exposed soil, low groundcover and a narrow line of plants,
 # leaving the sightline over the study and both benches open.
 for j in range(93):
  x,y=U(.12,6.54),U(.65,5.79)
  if ((x-4.85)**2+(y-5.12)**2<1.41 or surface.sample([x,y])[1]!='Site7 / Carr Soil'): continue
  grass(x,y,grade(x,y),U(.055,.225),True,10)
 for j in range(187):
  x,y=U(.36,6.86),U(.44,6.98)
  z,n=surface.sample([x,y])
  if n!='Site7 / Carr Soil':continue
  at(x,y,z+.006,U(0,6.28))
  face(rng.choice(['a3824a','b69c64','926634']),(-.032,0,0),(.008,-.019,.006),(.047,0,.007),(0,.02,.014))
 # Keep low planting and leaf litter outside the lamp foot and plinth.
 verts[tag,group]=[(c,t) for c,t in verts[tag,group] if
   np.min(np.linalg.norm(t[:,:2]-[3.99,2.69],axis=1))>.22 and
   np.min(np.linalg.norm(t[:,:2]-[4.85,5.12],axis=1))>1.10]
 # H8D8 canopy patches near the entrance and photo 1027 along the southeast walk.
 for x,y,h,s in [(-1.61,-7.08,8.6,-1),(-1.36,-9.07,10.4,-1),(-5.93,-9.73,11.2,-1),(-6.04,-19.8,12.7,-1),(-1.68,2.41,9.3,-1),(15.92,3.17,10.5,1),(27.54,6.23,11.3,1),(44.37,-8.74,9.6,1),(45.35,-10.44,10.2,1)]:
  tree(x,y,h,s)
 for i in range(16):shrub(-2.10+U(-.31,.31),-10.30-i*.74,U(.58,.98),True)
 for i in range(12):shrub(43.64+i*.39,-7.23+U(-.22,.10),U(.67,1.13))
 for i in range(7):shrub(47.61+U(-.29,.29),-8.65-i*.59,U(.92,1.38))
 for x,y,h in [(47.28,-8.06,3.88),(48.32,-10.16,4.39)]:
  at(x,y,label='evergreen')
  tube('634a3b',[0,0,-.10],[0,0,h],.107,.024)
  for j in range(72):
   z=h*(.18+j*.0108);a=j*2.399
   r=(1.08-z/h)*1.29*U(.68,1.24)
   q=np.array([cos(a)*r,sin(a)*r,z+U(-.24,.11)])
   tube(rng.choice(['485b30','3b502e','516639']),[0,0,z+.16],q,.184*r,.018,6)

def generate():
 global group
 change,adds,g=make()
 set_host(g)
 group='Entry';bank();pickup()
 group='Seating';seating()
 group='Lamp';lamp(3.99,2.69)
 group='Sculpture';sculpture()
 group='Planting';planting()
 for (_,k),vals in verts.items():
  name='Carr / '+k
  p=np.stack([v for c,v in vals]);col=np.stack([rgb(c) for c,v in vals])
  v=gl(p)[:,::-1].astype('f')
  normals=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]);length=np.linalg.norm(normals,axis=1)
  ok=length>1e-10
  v=v[ok];nv=np.repeat(normals[ok]/length[ok,None],3,axis=0)
  adds[name]=emit(name,dict(POSITION=v,NORMAL=nv,COLOR_0=np.repeat(col[ok],3,axis=0),indices=np.arange(len(v)*3)))|dict(material=k)
  print(name,len(v))
 with open('assets/placements.csv','w') as f:
  wr=csv.writer(f);wr.writerow(['group','item','S','D','E','N','base_H','rotation_rad']);wr.writerows(log)
 Path('build/spec.json').write_text(json.dumps(dict(changed=change,added=adds)))
if __name__=='__main__':generate()
