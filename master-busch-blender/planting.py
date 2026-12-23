# Preserve measured crown neighborhoods. Asymmetric branch domains bend coherently
# across UV splits and taper to zero at ground level.
from mathutils.kdtree import KDTree
trees=json.load(open('canopy.json'))
kd=KDTree(len(trees));data=[]
for i,(x,y,r,h,n) in enumerate(trees):
 z=grade(x,y)
 if z is None:
  z=min((p.z for v in O['bark'].data.vertices if (p:=local(v.co)) and abs(p.x-x)<.32 and abs(p.y-y)<.32),default=32.3)+.17
 kd.insert((x,y,0),i);data.append((x,y,r,h,z))
kd.balance()
def wind(p):
 x,y,z=p
 k=kd.find((x,y,0))[1];cx,cy,r,h,b=data[k]
 t=max(0,min(1.16,(z-b)/h))
 shift=t*r*(.096*sin(1.35*x+.4*y)+.112*cos(y*.99-.55*x)+.078*sin(z*.78))
 return Vector((.18*r*t*cos(k*1.83)+shift,.16*r*t*sin(k*.82)+shift*.44,r*t*(.075*cos(x*1.13+y*.55)+.053*sin(y*2.2)))),t,k
for name in ('bark','shadeleaf','spray','hedge'):
 o=O[name];me=o.data
 if name=='bark':
  b=bmesh.new();b.from_mesh(me)
  bmesh.ops.remove_doubles(b,verts=b.verts[:],dist=.00025)
  for f in b.faces:f.smooth=True
  for e in b.edges:e.smooth=e.calc_face_angle(2)<1.42
  b.to_mesh(me);b.free()
 arr=me.color_attributes.new(name='Summer variation',type='BYTE_COLOR',domain='POINT')
 for vert in me.vertices:
  p=local(vert.co);x,y,z=p
  delta,t,k=wind(p)
  hedge=name=='hedge' or (name=='shadeleaf' and z<34.49 and t<.35)
  if hedge:
   delta=Vector((.059*sin(y*3),.046*sin(x*3),.105*sin(x*3+y*.7)+.08*cos(4*y)))
   level=(z-33.03) if -12.5<x<-3 and -10.5<y<-8.3 else z-(grade(x,y) or 32.6)
   t=max(.01,min(1,level*.96))
  if name=='bark':
   tint=[min(1,.43+1.55*t)]*3
  else:
   v=min(1,max(.21,.24+.86*t+.12*sin(y*1.65+x*2.18)+.07*cos(3*z)))
   tint=[v*(.85+.15*cos(k*2.7)),v,v*(.76+.18*sin(x*3.3))]
  arr.data[vert.index].color=(*tint,1)
  vert.co=world(*(p+delta))
 me.update()
# Flared buttress roots, open twig forks and clustered leaf tips at varying angles.
parts={}
for i,(x,y,r,h,g) in enumerate(data):
 if grade(x,y) is None:continue
 radius=min(.27,h*.025)
 for j in range(6):
  a=j*1.047+i*.71
  end=rng.uniform(1.54,2.07)*radius
  X=x+end*cos(a);Y=y+end*sin(a)
  mid=(x+1.03*radius*cos(a),y+1.03*radius*sin(a),g+.102*radius)
  rail('Twig',(x+.49*radius*cos(a),y+.49*radius*sin(a),g+.86*radius),mid,radius*.46,radius*.364,5)
  rail('Twig',mid,(X,Y,(grade(X,Y) or g)-.046),radius*.375,radius*.08,5)
# Extra branches and silhouette sprays share the existing Blender material.
def leafgroup(b,base,angle,h,width,slope):
 right=Vector((cos(angle),sin(angle),0))
 axis=Vector((-sin(angle)*sin(slope),cos(angle)*sin(slope),cos(slope)))
 a=base-right*width*.5;d=base+right*width*.5
 corners=[a,d,d+h*axis,a+h*axis]
 f=b.faces.new([b.verts.new(world(*p)) for p in corners])
 layer=b.loops.layers.uv.active
 for l,t in zip(f.loops,[(0,0),(1,0),(1,1),(0,1)]):l[layer].uv=t
b=bmesh.new();b.loops.layers.uv.new()
for i,(x,y,r,h,g) in enumerate(data):
 for j in range(32):
  a=j*2.4+i;t=rng.uniform(.48,.93)
  s=rng.uniform(.56,.96)*r*(1.18-.63*t)
  p=Vector((x+s*cos(a),y+s*sin(a),g+h*t))
  p+=wind(p)[0]
  tip=p+Vector((cos(a)*r*.18,sin(a)*r*.18,.059*h))
  if j%4==0:rail('Twig',p,tip,.021,.005,4)
  leafgroup(b,p,a+pi*.5,r*.47,r*.48,rng.uniform(-1.25,-.32))
batch('Outer foliage','spray',b,group='04 • Landscape')
# Groundcover is confined to existing soil or turf surfaces.
greens=tree([O['walk_turf'],O['walk_soil']])
for i in range(1180):
 x,y,r,h,g=rng.choice(data);a=rng.uniform(0,pi*2);s=rng.uniform(.29,1.36)
 x+=s*cos(a);y+=s*sin(a)
 if i<530:
  x=rng.uniform(-12.13,-3.32);y=rng.choice([-10.09,-8.68])+rng.uniform(-.061,.061)
  z=33.143
 else:
  point=greens.ray_cast(world(x,y,39),(0,0,-1),11)[0]
  if point is None:continue
  z=point.z+34.991
 for j in range(3):
  angle=rng.random()*pi*2;d=Vector((cos(angle),sin(angle),0))
  lateral=Vector((-d.y,d.x,0))*rng.uniform(.006,.024)
  side=rng.uniform(.04,.19)
  start=Vector((x,y,z))+d*.028
  H=rng.uniform(.076,.25) if i<530 else rng.uniform(.032,.105)
  middle=start+d*side*.32+Vector((0,0,H*.73))
  end=start+d*side+Vector((0,0,H))
  b=bm(rng.choice(['Blade','Grass shadow','Grass shadow','Fiber']))
  vs=[b.verts.new(world(*p)) for p in (start-lateral,start+lateral,middle+lateral*.58,middle-lateral*.58,end)]
  b.faces.new(vs[:4]);b.faces.new((vs[3],vs[2],vs[4]))
for name,b in parts.items():batch('Planting • '+name,name,b,group='04 • Landscape')
