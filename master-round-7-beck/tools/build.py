"""Build the northwest approach from the registered scan, keeping all dimensions editable."""
from cut import *
# Eight risers, measured nose axes across the middle of the stair.
noses=[10.912,11.214,11.524,11.827,12.133,12.43,12.72,13.005]
levels=[34.114,34.268,34.421,34.572,34.722,34.877,35.032,35.182,35.316]
lo=[(2.52,34.118),(3.3,34.13),(3.755,34.144),(4.905,34.199),(5.905,34.273),
 (6.905,34.345),(7.905,34.427),(8.905,34.499),(9.905,34.566),(10.37,34.599)]
hi=[(4.43,35.097),(4.905,35.074),(5.905,34.992),(6.905,34.924),
 (7.905,34.822),(8.905,34.732),(9.905,34.655),(10.37,34.62)]
head=[(10.44,35.097),(11.82,35.097),(13.36,35.167),(14.61,35.216),(15.85,35.27),(17.46,35.27)]
def height(stops,s):return float(np.interp(s,*zip(*stops)))
def slab(k,a,b,y,Y,h,H=None,across=False):
 if H==None:H=h
 u,v=(h,H) if across else (H,h)
 face(k,(a,y,h),(b,y,u),(b,Y,H),(a,Y,v))
def joint(a,b):
 a,b=np.array(a),np.array(b);u=np.cross([0,0,1],b-a);u*=.005/np.linalg.norm(u)
 a[2]+=.002;b[2]+=.002;face('Joint',a-u,b-u,b+u,a+u)
def ground():
 # Drainage falls across the door apron, while the slab edge matches the full stone sill.
 x=[7.40,7.90,8.34,8.68,8.90,9.36,9.82,10.44,10.68,noses[0]]
 t=[.016,.21,.63,1.24,1.86,2.27,2.52]
 # Heights above H34 in millimetres. Smooth the noisy perimeter and lock the sill.
 h=34+.001*np.array([
 [96,96,96,96,96,96,108,110,113,114],
 [101,94,86,84,81,79,100,111,113,114],
 [99,77,67,64,65,71,89,107,114,114],
 [93,69,58,54,56,67,87,106,114,114],
 [105,88,72,69,78,87,101,111,114,114],
 [115,109,100,101,104,108,113,116,114,114],
 [118,118,118,118,118,118,118,118,114,114]])
 for i,(a,b) in enumerate(zip(x,x[1:])):
  face('Landing',(a,-.008,h[0,i]),(b,-.008,h[0,i+1]),(b,.016,h[0,i+1]),(a,.016,h[0,i]))
 for j,(y,Y) in enumerate(zip(t,t[1:])):
  for i,(a,b) in enumerate(zip(x,x[1:])):
   face('Landing',(a,y,h[j,i]),(b,y,h[j,i+1]),(b,Y,h[j+1,i+1]),(a,Y,h[j+1,i]))
   if j==1:joint((a,y,h[j,i]),(b,y,h[j,i+1]))
 joint((10.55,.001,34.114),(10.55,2.52,34.117))
 for i,x in enumerate(noses):
  z,Z=levels[i:i+2]
  # The open side of each riser faces decreasing station.
  face('Riser',(x,0,z),(x,0,Z),(x,2.52,Z),(x,2.52,z))
  slab('Tread',x,noses[i+1] if i<7 else 13.32,0,2.52,Z)
  # Narrow darker aggregate at the leading edge, independent of camera direction.
  slab('Lip',x+.003,x+.016,.002,2.518,Z+.0015)
 for a,b,z,Z in [(13.32,13.56,35.316,35.278),(13.56,15.85,35.278,35.27),(15.85,17.46,35.27,35.27)]:
  slab('Top',a,b,0,2.52,z,Z);joint((a,0,z),(a,2.52,z))
 slab('Top',15.85,17.46,2.52,2.92,35.27)
 for (a,z),(b,Z) in zip(head,head[1:]):
  slab('Ramp',a,b,2.92,4.43,z,Z)
  if a>10.44:joint((a,2.92,z),(a,4.43,z))
 for stops,x,X in [(lo,8.90,10.44),(hi,10.44,11.94)]:
  for (a,z),(b,Z) in zip(stops,stops[1:]):slab('Ramp',x,X,a,b,z,Z,True)
  for y in ([3.62,5.58,7.42,9.19] if stops==lo else [4.43,6.45,8.47]):
   z=height(stops,y);joint((x,y,z),(X,y,z))
 for x,X,z in [(8.9,10.44,lo[-1][1]),(10.44,11.94,hi[-1][1])]:
  slab('Ramp',x,X,10.37,10.90,z,34.608,True)
  slab('Ramp',x,X,10.90,11.96,34.608,34.621,True)
  joint((x,10.37,z),(X,10.37,z))
 # Wall between the ramp flights and the disappearing concrete edge at the turn.
 cuts=sorted(set([y for y,z in lo+hi]+[2.92,10.90]))
 def delta(s,k):return height(k,s) if s<=10.37 else 34.608
 for a,b in zip(cuts,cuts[1:]):
  if b<=2.92: continue
  v=[(10.44,a,delta(a,lo)),(10.44,a,delta(a,hi)),(10.44,b,delta(b,hi)),(10.44,b,delta(b,lo))]
  face('Curb',*v[:3])
  if b<10.90:face('Curb',v[0],v[2],v[3])
 # Short sill wall under the upper pipe guard.
 for (a,z),(b,Z) in zip(head[2:],head[3:]):
  if a>=15.85:break
  for x,X in zip([a,13.56] if a==13.36 else [a],[13.56,b] if a==13.36 else [b]):
   L,R=height(head,x),height(head,X)
   stops=[(13.32,35.316),(13.56,35.278),(15.85,35.27)]
   h,H=height(stops,x),height(stops,X)
   face('Curb',(x,2.92,L),(x,2.92,h),(X,2.92,H))
   if H>R:face('Curb',(x,2.92,L),(X,2.92,H),(X,2.92,R))
   slab('Curb',x,X,2.52,2.92,h,H)
def wall(x,X,y,Y,H,top=True,end=.02):
 # Brick faces, cap overhang and thin joint below the precast coping.
 z=H-.125 if top else H
 block('Brick',x,X,y,Y,33.81,z,False)
 if not top:return
 block('Dark',x-.004,X+.004,y-.004,Y+.004,z,z+.013)
 # Butt the equal-height caps cleanly at right angles.
 if X==8.90 and y==2.52:Y-=end
 if x==8.51 and y==2.89:y+=end
 if X==17.46:X-=end
 if x==17.46:x+=end
 x-=end;X+=end;y-=end;Y+=end
 count=max(1,round(max(X-x,Y-y)/1.19))
 for i in range(count):
  a,b=i/count,(i+1)/count
  inset=.0025
  if X-x>Y-y:block('Stone',x+(X-x)*a+inset,x+(X-x)*b-inset,y,Y,z+.013,H)
  else:block('Stone',x,X,y+(Y-y)*a+inset,y+(Y-y)*b-inset,z+.013,H)
def masonry():
 wall(7.04,7.40,0,2.89,38.57)
 wall(7.4,8.90,2.52,2.89,37.79)
 wall(8.51,8.90,2.89,11.96,37.79)
 wall(8.51,12.32,11.96,12.34,37.90)
 wall(11.94,12.32,4.43,11.96,37.00)
 wall(12.32,12.50,4.43,4.82,35.82)
 wall(12.50,17.46,4.43,4.82,36.66)
 wall(17.46,17.81,2.52,4.82,36.66)
 wall(10.44,13.36,2.52,2.92,36.68)
def rail():
 # Formed stainless rails attached to the brick, with stand-offs and flanges.
 def bracket(x,y,z,dx,dy):
  a=np.array([x,y,z]);v=np.array([dx,dy,0]);b=a+v
  rod('Rail',a,b,.014);rod('Rail',a,a+.15*v,.048)
  rod('Rail',b-[0,0,.01],b+[0,0,.065],.014)
 for x in [10.98,11.8,12.62,13.22]:
  bracket(x,0,35.003+(x-10.88)*.5-.065,0,.092)
 pipe('Rail',[(10.88,.015,35.003),(10.88,.092,35.003),(13.23,.092,36.178),(13.23,.015,36.178)])
 for x,k,start,side in [(8.9,lo,2.88,1),(11.94,hi,4.43,-1)]:
  v=x+.095*side
  pts=[(v,d,z+.791) for d,z in k if d>=start]
  if start<3:pts.insert(0,(v,start,height(k,start)+.791))
  else:pts=[(15.9,4.335,36.062),(11.84,4.335,35.888)]+pts[1:]
  if start<3:pts.insert(0,(8.90,2.88,pts[0][2]))
  pts.append((x,pts[-1][1],pts[-1][2]))
  pipe('Rail',pts,.02)
  for y in np.arange(start+.21,10.31,1.17):
   bracket(x,y,height(k,y)+.725,.095*side,0)
 for x in [12.15,13.44,14.66,15.83]:bracket(x,4.43,height(head,x)+.725,0,-.095)
 # Inner rail on the lower flight, separate from the multi-bar guard above.
 pts=[(10.34,d,z+.79) for d,z in lo]
 pts[0]=(10.34,2.73,34.918)
 pipe('Rail',pts)
 for y in np.linspace(2.8,10.28,7):
  z=height(lo,y);rod('Rail',(10.34,y,z-.01),(10.34,y,z+.79),.021)
  rod('Shoe',(10.34,y,z-.006),(10.34,y,z+.013),.044)
 # Five rails and uprights on the return and upper connector.
 for i in range(5):
  lift=1.031-i*.202
  pts=[(10.518,d,z+lift) for d,z in [(3.01,35.097)]+hi]
  pts[-1]=(10.518,10.29,height(hi,10.29)+lift)
  if not i:pts=[(10.518,3.01,35.09)]+pts+[(10.518,10.29,34.62)]
  pipe('Rail',pts,.024 if i==0 else .018,.148)
  pts=[(13.36,2.785,35.27+lift),(15.78,2.785,35.27+lift)]
  if not i:pts.append((15.78,2.785,35.265))
  pipe('Rail',pts,.024 if i==0 else .018,.14)
 for y in np.linspace(4.14,9.34,6):
  z=height(hi,y)
  rod('Rail',(10.518,y,z-.01),(10.518,y,z+1.03),.022)
 for x in [13.55,14.65]:
  rod('Rail',(x,2.785,35.265),(x,2.785,36.30),.022)
 rod('Rail',(14.65,2.785,36.04),(14.65,2.891,36.04),.014)
 pipe('Rail',[(13.36,2.888,36.04),(15.59,2.888,36.04),(15.68,2.785,36.04)],.02)
def door():
 # Replace the single trial panel, retaining the existing frame reference and reveal.
 a,b,z,t=7.53,9.36,34.096,36.35
 block('Sill',a,b,-.32,-.008,z-.068,z)
 block('Edge',a,b,-.30,-.078,z,z+.012)
 for u in [a,b-.062]:block('Frame',u,u+.062,-.306,-.219,z+.012,t)
 block('Frame',a+.062,b-.062,-.305,-.219,t-.07,t)
 block('Frame',a+.062,b-.062,-.326,-.312,z+.012,t-.07)
 for L,R in [(7.596,8.441),(8.45,9.294)]:
  block('Metal',L,R,-.311,-.269,z+.018,t-.076)
  for H in [34.34,35.17,36.025]:
   u=L if L<8 else R
   block('Edge',u-.024,u+.024,-.269,-.254,H,H+.105)
   rod('Frame',(u,-.249,H),(u,-.249,H+.105),.009)
 block('Frame',7.608,8.433,-.269,-.224,35.004,35.114)
 block('Bar',7.626,8.375,-.224,-.164,35.038,35.096)
 block('Edge',8.365,8.433,-.225,-.172,35.016,35.126)
 block('Bar',8.466,8.531,-.269,-.253,35.013,35.308)
 pipe('Edge',[(8.492,-.252,35.073),(8.492,-.192,35.073),(8.492,-.192,35.262),(8.492,-.252,35.262)],.011,.035)
 rod('Disc',(8.007,-.269,35.74),(8.007,-.267,35.74),.078,32)
 # A circular sticker is legible as a shape only.
 block('Frame',7.939,8.075,-.267,-.265,35.728,35.752)
def details():
 # Landing cover, mat and drain fittings below the exposed galvanized conduit.
 rod('Shoe',(8.68,1.24,34.043),(8.68,1.24,34.061),.177,48)
 rod('Drain',(8.68,1.24,34.061),(8.68,1.24,34.063),.163,48)
 # Grate slots with a central web in the scan's plan view.
 for d in np.arange(-.128,.129,.026):
  L=math.sqrt(.149**2-d**2)
  for a,b in [(-L,-.012),(.012,L)]:
   def pt(u,v):return (8.68+u*.925-v*.38,1.24+u*.38+v*.925,34.0637)
   face('Groove',pt(d-.006,a),pt(d+.006,a),pt(d+.006,b),pt(d-.006,b))
 # Conform the mat to the shallow fall, including the rotation seen in plan.
 def matpt(a,b):
  x=7.954+.97*a+.23*b;y=2.025-.23*a+.97*b
  q=next(t for t in out['Landing'] if sh.Polygon(np.array(t)[:,:2]).covers(sh.Point(x,y)))
  z=np.array([x,y,1])@np.linalg.solve(np.c_[q[:,:2],np.ones(3)],q[:,2])
  return (x,y,z+.008)
 for i in range(12):
  for j in range(12):
   a=(i-6)*.060;b=(j-6)*.061
   face('Mat',matpt(a,b),matpt(a+.06,b),matpt(a+.06,b+.061),matpt(a,b+.061))
 pipe('Conduit',[(7.40,.023,36.48),(7.426,.023,36.48),(7.426,2.48,36.48),(7.49,2.495,36.48),(8.931,2.495,36.48),(8.931,2.774,36.48),(8.931,2.774,34.80)],.012)
 pipe('Conduit',[(7.426,.236,36.48),(7.426,.236,34.67),(7.4,.236,34.65)],.011)
 block('Bar',7.40,7.441,.187,.29,34.597,34.695)
 for y in [.52,1.72,2.25]:block('Rail',7.40,7.447,y-.013,y+.013,36.45,36.51)
 block('Rail',7.40,7.462,2.129,2.26,36.398,36.544)
 rod('Rail',(7.46,2.195,36.46),(7.659,2.195,36.366),.054)
 rod('Dark',(7.659,2.195,36.366),(7.672,2.195,36.36),.045)
 block('Rail',8.9,9.01,2.694,2.859,34.838,35.074)
 rod('Shoe',(8.90,2.775,34.736),(9.008,2.775,34.736),.068)
 block('Dark',12.14,12.54,0,.042,35.173,35.396)
 for i in range(9):block('Bar',12.149,12.531,.042,.051,35.18+i*.023,35.19+i*.023)
 for x,y,z,side in [(10.435,11.96,35.438,-1),(11.253,2.92,35.834,1)]:
  block('Frame',x-.175,x+.175,min(y,y+side*.096),max(y,y+side*.096),z-.136,z+.136)
  block('Lamp',x-.13,x+.13,min(y+side*.096,y+side*.103),max(y+side*.096,y+side*.103),z-.10,z+.064)
  block('Dark',x-.19,x+.19,min(y,y+side*.16),max(y,y+side*.16),z+.09,z+.148)
 # Separate fixture near the head of the steps.
 block('Frame',13.66,13.96,0,.095,35.46,35.65)
 block('Lamp',13.68,13.94,.095,.10,35.48,35.625)
 pipe('Conduit',[(13.81,.021,35.27),(13.81,.021,35.5)],.012)
def plants():
 # Photo 0978 dry grass at the crest. Individual blades and seed heads are illustrative.
 rng=np.random.default_rng(4145)
 for x,y,h in [(7.72,3.47,37.00),(8.0,4.22,36.90),(7.93,5.04,36.93),(7.85,6.56,37.00),(7.92,7.36,36.94)]:
  for j in range(180):
   a=rng.random()*6.283;u=np.array([np.cos(a),np.sin(a),0]);v=np.array([-u[1],u[0],0])
   r=rng.uniform(.0,.32)
   stem=np.array([x,y,h-.36])+r*u
   length=rng.uniform(1.60,2.30)-r*1.6
   mid=stem+u*r*.4+[0,0,length*.62]
   tip=stem+u*(r*1.51+.08)+[0,0,length]
   m='Reeds' if j%3 else 'Straw'
   face(m,stem-v*.019,stem+v*.019,mid+v*.012,mid-v*.012)
   face(m,mid-v*.012,mid+v*.012,tip)
   if j%6==0:
    head=tip-[0,0,.13]
    face('Straw',head,tip+v*.025,tip+[0,0,.123],tip-v*.025)
 # Sparse windblown leaves along the raised edge of the ramp and foot of the stairs.
 for j in range(198):
  if j<114:
   y=rng.uniform(4.83,10.2);x=10.39-rng.random()**3*.18;z=height(lo,y)
  elif j<170:
   x=rng.uniform(10.69,10.88);y=rng.choice([.09,2.43])+rng.uniform(-.065,.065);z=34.114
  else:
   x=rng.uniform(7.42,7.64);y=rng.uniform(.04,.30);z=34.101
  a=rng.random()*6.283;u=np.array([np.cos(a),np.sin(a),0]);v=np.array([-u[1],u[0],0])
  p=np.array([x,y,z+.005])
  face('Leaves' if j%3 else 'Ochre',p-u*.039,p-v*.024,p+u*.032+[0,0,.008],p+v*.023)
 # The scan texture shows loose litter at D~7.1 on the upper run, above the slab.
 # Keep it in the removable planting layer, independent of the walk surface.
 for j in range(570):
  d=rng.triangular(6.37,7.14,7.85)
  width=max(.05,1-abs(d-7.14)*1.26)
  x=11.903-.97*width*rng.random()**1.5
  depth=.095*width*((x-10.92)/.99)
  z=height(hi,d)+rng.uniform(.005,.006+depth)
  a=rng.random()*6.283;u=np.array([np.cos(a),np.sin(a),0]);v=np.array([-u[1],u[0],0])
  p=np.array([x,d,z]);size=rng.uniform(.028,.057)
  face('Leaves' if j%4 else 'Ochre',p-u*size,p-v*size*.55+[0,0,.012],p+u*size+[0,0,.005],p+v*size*.55)
def build():
 changes=cut()
 ground();masonry();rail();details();door();plants()
 doc=dict(changed=changes,added={},door={})
 for m,f in out.items():
  desc=export(m,f)
  if m in ['Sill','Frame','Bar','Metal','Edge','Disc']:
   doc['door'][m]=desc
  else:
   layer=WALK if m in ('Top','Landing','Tread','Ramp','Turf') else GROUP
   label=m+' Planting' if m in ('Reeds','Straw','Leaves','Ochre') else m
   doc['added'][layer+label]=dict(material=m,**desc)
 Path('build/spec.json').write_text(json.dumps(doc))
if __name__=='__main__':build()
