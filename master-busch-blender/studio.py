"""Rebuild 3834 in Blender 4.5. All sculpting happens on a copy of the pinned site."""
import bpy,bmesh,json,math,os,sys,hashlib,random
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from math import pi,cos,sin
from pathlib import Path
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.world=bpy.data.worlds.new('Busch • diffuse daylight')
scene.world.light_settings.distance=3.5
scene.render.engine='CYCLES'
scene.cycles.samples=24
scene.cycles.seed=3834
scene.render.bake.margin_type='EXTEND'
scene.render.bake.margin=5
scene.render.bake.use_clear=True
scene.render.bake.use_selected_to_active=False
scene.unit_settings.system='METRIC'
src=Path('../master-busch-realism/out')
assert hashlib.sha256((src/'manifest.json').read_bytes()).hexdigest()=='ff2fd4878fb226788dcc41d084eb34a826d1a1aced06d6eec2e6dd2b6f95a590'
a=next(a for a in json.load(open(src/'manifest.json'))['assets'] if a['source']=='BSC')
assert hashlib.sha256((src/a['path']).read_bytes()).hexdigest()==a['sha256']
bpy.ops.import_scene.gltf(filepath=str((src/a['path']).resolve()),merge_vertices=True)
O=bpy.data.objects
root=O['RUL_BSC']
objects=list(root.children)
org=Vector((-1676.52303757,-220.47247824,-35))
U=Vector((-.39,.920815,0)).normalized();V=Vector((U.y,-U.x,0))
def world(x,y,z):return org+U*x+V*y+Vector((0,0,z))
def local(p):
 d=p-org
 return Vector((d.dot(U),d.dot(V),d.z))
def select(obs):
 bpy.ops.object.select_all(action='DESELECT')
 for o in obs:o.select_set(True)
 bpy.context.view_layer.objects.active=obs[0]
def category(o,name):
 col=bpy.data.collections.get(name)
 if not col:
  col=bpy.data.collections.new(name);scene.collection.children.link(col)
 for c in list(o.users_collection):c.objects.unlink(o)
 col.objects.link(o)
for o in objects:
 o.data.name=o.name+' • 3834'
 cat='04 • Landscape' if o.name in ('spray','shadeleaf','hedge','bark','soil') else '02 • Windows' if o.name.endswith('glass') else '03 • Ground' if o.name.startswith(('walk','surface','curb')) else '01 • Architecture and fixtures'
 category(o,cat)
# Local surface probes at the actual unmodified layer coordinates.
def tree(obs):
 verts=[];faces=[]
 for o in obs:
  n=len(verts)
  verts.extend(v.co.copy() for v in o.data.vertices)
  faces.extend([i+n for i in f.vertices] for f in o.data.polygons)
 return BVHTree.FromPolygons(verts,faces,all_triangles=True)
surf=tree([o for o in objects if o.name.startswith('walk_')])
def grade(x,y):
 p=surf.ray_cast(world(x,y,45),(0,0,-1),18)[0]
 return p.z+35 if p else None
rng=random.Random(3834)
def mat(name,hex,rough,metal=0):
 m=bpy.data.materials.new(name);m.use_nodes=True;m.use_backface_culling=False
 b=m.node_tree.nodes.get('Principled BSDF')
 b.inputs['Base Color'].default_value=[(k/255)**2.2 for k in bytes.fromhex(hex)]+[1]
 b.inputs['Metallic'].default_value=metal;b.inputs['Roughness'].default_value=rough
 return m
mat('Powder coat','282629',.45,.24)
mat('Recess','16171b',.84)
mat('Machined steel','a2a196',.31,.55)
mat('Cut stone','baae9b',.74)
mat('Painted piping','ae182b',.57)
mat('Cast joint','756b61',.91)
mat('Twig','51402e',.87)
mat('Blade','91a446',.83)
mat('Grass shadow','475823',.89)
mat('Fiber','856740',.88)
def make(name,mesh,m,cat):
 o=bpy.data.objects.new(name,mesh);o.parent=root;category(o,cat)
 o.data.materials.append(bpy.data.materials[m]);objects.append(o)
 return o
def batch(name,m,b,bevel=0,group='05 • Fabrication'):
 mesh=bpy.data.meshes.new(name)
 b.to_mesh(mesh);b.free();mesh.update()
 o=make(name,mesh,m,group)
 if bevel:
  mod=o.modifiers.new('Rolled edge','BEVEL');mod.width=bevel;mod.segments=2;mod.limit_method='ANGLE';mod.use_clamp_overlap=False
 return o
parts={}
def bm(name):
 if name not in parts:parts[name]=bmesh.new()
 return parts[name]
def rail(m,a,b,r,R=None,n=8):
 a=world(*a);b=world(*b);v=b-a
 f=Matrix.Translation((a+b)*.5)@v.to_track_quat('Z','Y').to_matrix().to_4x4()
 bmesh.ops.create_cone(bm(m),cap_ends=True,segments=n,radius1=r,radius2=R if R else r,depth=v.length,matrix=f)
def block(m,x,y,h,w,d,H,theta=0):
 axes=Matrix((U*cos(theta)+V*sin(theta),U*sin(theta)-V*cos(theta),Vector((0,0,1)))).transposed()
 f=Matrix.Translation(world(x,y,h+H/2))@axes.to_4x4()@Matrix.Diagonal((w,d,H,1))
 bmesh.ops.create_cube(bm(m),size=1,matrix=f)
def rim(m,x,y,z,r,thickness,n=32):
 for i in range(n):
  a=i*2*pi/n;b=(i+1)*2*pi/n
  rail(m,(x+r*cos(a),y+r*sin(a),z),(x+r*cos(b),y+r*sin(b),z),thickness,n=5)
# Fabrication detail anchored to existing openings, no new entries.
for x,X,y,h in [(-3.07,7.19,-9.03,32.73),(-18.8,-12.52,-14.87,32.14)]:
 z=h+3.03
 rail('Painted piping',(x,y+.072,z+.021),(X,y+.072,z+.021),.022)
 for k in [x,X]:
  rail('Painted piping',(k,y+.06,z),(k,y+.06,z+.89),.021)
  for j in range(10):
   def arc(t):return (k,y-.46+.52*cos(t),z+.89+.52*sin(t))
   rail('Painted piping',arc(j*pi/20),arc((j+1)*pi/20),.021,n=6)
 for u in np.arange(x+.8,X,.96):
  block('Machined steel',u,y-.5,z-.09,.164,.19,.018)
  block('Cut stone',u,y-.5,z-.101,.133,.168,.016)
 for v in [y-.215,y-1.03]:block('Machined steel',(x+X)/2,v,z-.087,X-x,.038,.022)
for x,y,w,h in [(4.425,-10.72,2.42,32.73),(-8.1,-21.7,2.05,32.12),(-15.65,-16.29,2.31,32.14)]:
 for sign in [-1,1]:
  X=x+sign*(w*.25)
  for dh in [.81,1.21]:
   rail('Machined steel',(x+sign*.118,y+.056,h+dh),(x+sign*.118,y+.079,h+dh),.041,n=12)
  for dh in [.23,1.05,1.93]:
   center=x+sign*(w*.5-.035)
   rail('Powder coat',(center,y+.067,h+dh),(center,y+.067,h+dh+.141),.016)
  block('Machined steel',X,y+.061,h+.019,w/2-.05,.015,.09)
  block('Powder coat',X,y+.083,h+2.066,w/2-.07,.039,.045)
  block('Recess',X,y+.071,h+.156,w/2-.12,.018,.016)
 for s in [-1,1]:block('Recess',x+s*(w/2+.012),y+.064,h,.034,.044,2.18)
# Planter coping joints, reveals, lower drip edge.
for x,X,y,d,h in [(-12.55,-3,-10.41,.42,33.12),(-12.55,-3,-8.365,.45,33.12),(-32,-16.65,-12.1,.46,32.78),(-32,-16.65,-10.15,.40,33.16)]:
 for k in np.linspace(x,X,round((X-x)/1.21)+1)[1:-1]:block('Cast joint',k,y,h+.001,.011,d+.006,.109)
 block('Recess',(x+X)/2,y,h-.014,X-x,d-.02,.014)
# Build glazing beads directly from the actual glass edge positions.
for o in list(objects):
 if not o.name.endswith('_glass'):continue
 for p in o.data.polygons:
  for i,j in p.edge_keys:
   if i>j:continue
   A,B=[local(o.data.vertices[k].co) for k in [i,j]]
   if (A-B).length<1.3 or (abs(A.z-B.z)>.001 and (A.xy-B.xy).length>.01):continue
   if abs(A.z-B.z)>.001:
    if A.x<-2.94 and A.y<-15 and B.z<40:continue
   # Narrow rubber seals at pane edges.
   rail('Recess',A,B,.016,n=5)
for x,y in [(-1.73,-9.24),(.91,-9.24),(8.6,-9.55)]:
 h=grade(x,y)+.006
 for s in [-.85,.85]:
  for v in [y-.14,y+.25]:
   rail('Powder coat',(x+s,v,h-.028),(x+s,v,h+.033),.063,n=12)
  rail('Powder coat',(x+s,y-.145,h+.64),(x+s,y+.217,h+.64),.029)
  for v in [-.143,.242]:
   rail('Machined steel',(x+s-.03,y+v,h+.442),(x+s+.03,y+v,h+.442),.017)
for x,y in [(-11.5,-6.7),(-6.3,-6.7),(-22.6,-6.3)]:
 h=grade(x,y)
 for z,r in [(.115,.294),(.89,.301),(1.01,.332)]:rim('Powder coat',x,y,h+z,r,.017,20)
 rim('Machined steel',x,y,h+1.016,.219,.006,24)
for x,y in [(-17,-5.74),(-12.14,-7.12),(-6.55,-7.1),(29,-3.61)]:
 h=grade(x,y)
 rail('Powder coat',(x,y,h-.028),(x,y,h+.076),.204,.175,12)
 for j in range(4):
  a=pi*j/2+.785;X=x+.147*cos(a);Y=y+.147*sin(a)
  rail('Machined steel',(X,Y,h+.071),(X,Y,h+.096),.016,n=6)
 block('Powder coat',x,y+.215,h+4.285,.343,.674,.03)
# Shallow cap courses, construction joints and corner returns on the blind wall
for y in [-15.7,-12.52,-9.72]:
 block('Cast joint',7.126,y,32.58,.014,.022,4.14)
block('Cast joint',7.148,-15.6,32.42,.082,11.92,.294)
block('Cut stone',7.158,-15.6,32.708,.101,11.92,.045)
for i in range(11):
 x=-2.99+i*.999
 block('Recess',x,-9.709,37.105,.011,.029,.089)
for name,b in parts.items():
 batch('Detail • '+name,name,b,{'Cut stone':.003}.get(name,0))
# Editable bevel modifiers on welded hard-surface parts. No remeshing of ground.
for name,width in [('frame',.004),('bronze',.008),('cement',.009),('soffit',.006),('sill',.011),('red',.005),('brick',.006),('black',.004)]:
 o=O[name];b=bmesh.new();b.from_mesh(o.data)
 bmesh.ops.remove_doubles(b,verts=b.verts[:],dist=.00028)
 bmesh.ops.dissolve_limit(b,angle_limit=.0007,verts=[],edges=[e for e in b.edges if e.is_manifold and e.calc_face_angle()<.0007],delimit={'UV'})
 # Source box strips wind inward along vertical edges, even though the caps face out.
 if name in ('brick','cement','frame','sill','black','bronze','soffit','red'):
  b.normal_update()
  bmesh.ops.reverse_faces(b,faces=[f for f in b.faces if abs(f.normal.z)<.001])
 b.to_mesh(o.data);b.free();o.data.update()
 mod=o.modifiers.new('Edge glint • metres','BEVEL');mod.width=width;mod.segments=1;mod.limit_method='ANGLE';mod.angle_limit=.83
 mod.use_clamp_overlap=True
b=bmesh.new();b.from_mesh(O['metal'].data);b.normal_update()
bmesh.ops.reverse_faces(b,faces=[f for f in b.faces if abs(f.normal.z)<.001])
b.to_mesh(O['metal'].data);b.free()
bpy.context.view_layer.update()
exec(Path('bake.py').read_text())
if Path('planting.py').exists():exec(Path('planting.py').read_text())
if Path('materials.py').exists():exec(Path('materials.py').read_text())
select([root])
bpy.context.preferences.filepaths.save_version=0
for area in bpy.context.screen.areas:
 if area.type=='VIEW_3D':
  space=area.spaces.active
  space.region_3d.view_location=world(1,-11,34)
  space.region_3d.view_distance=34
  space.region_3d.view_rotation=(world(-21,15,44)-world(1,-11,34)).to_track_quat('Z','Y')
  space.clip_end=5000;space.overlay.show_floor=False;space.shading.color_type='TEXTURE'
bpy.ops.wm.save_as_mainfile(filepath=str(Path('Busch-3834.blend').resolve()),compress=True)
bpy.ops.export_scene.gltf(filepath=str(Path('cache/model.glb').resolve()),export_apply=True,export_tangents=True,export_yup=True,export_image_format='AUTO',export_vertex_color='ACTIVE',export_active_vertex_color_when_no_material=True)
