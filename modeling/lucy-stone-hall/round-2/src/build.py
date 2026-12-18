"""4153 exterior only. Run from this folder with the local bpy environment."""
from plan import *
import sys,bpy
from collections import defaultdict
draft='--block' in sys.argv
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene
root=bpy.data.objects.new('RUL_LSH',None)
scene.collection.objects.link(root)
root['rutgers_id']='4153'
root['placement']='EPSG 6526 / NAVD88. Provisional arcade. See HANDOFF.md'
prefix='RUL_LSH_'
mats={}
def material(name,color,rough=.52,metal=0,alpha=1):
    m=bpy.data.materials.new(prefix+name)
    v=tuple(((i/255+.055)/1.055)**2.4 for i in bytes.fromhex(color))+(alpha,)
    m.diffuse_color=v
    m.use_nodes=True
    p=m.node_tree.nodes['Principled BSDF']
    for field,val in [('Base Color',v),('Metallic',metal),('Roughness',rough),('Alpha',alpha)]:p.inputs[field].default_value=val
    if alpha<1:m.surface_render_method='BLENDED'
    mats[name]=m
for m,c,r,t in [('Brick','874f44',.84,0),('Fascia','dccfb9',.78,0),('Column','c8bbaa',.74,0),('Soffit','bfaf9b',.85,0),('Roof','b2b0a5',.9,0),('Cap','887e71',.55,.23),('Wall','76483d',.83,0),('Spandrel','59473d',.54,.15),('Bronze','483c36',.34,.48),('Seal','241e1a',.67,.02),('Glass','53707c',.17,.36),('Pale','9eaeb0',.23,.27),('Linen','bbb7a8',.47,.09),('Ink','312c28',.37,.34),('Steel','938675',.34,.47),('Vent','394b51',.22,.33)]:
 material(m,c,r,t)
groups=defaultdict(lambda:defaultdict(list))
def face(group,mat,*points):
    groups[group][mat].append(points)
class Wall:
    # Horizontal increases to viewer right. Depth is positive toward viewer.
    def __init__(self,group,x,y,dx,dy):
        self.group,self.x,self.y,self.dx,self.dy=group,x,y,dx,dy
    def p(self,u,z,d):return (self.x+self.dx*u+self.dy*d,self.y+self.dy*u-self.dx*d,z)
    def panel(self,mat,a,b,z,h,d=0,back=None):
        if b-a<1e-5 or h-z<1e-5:return
        p=[self.p(u,t,d) for u,t in [(a,z),(b,z),(b,h),(a,h)]]
        face(self.group,mat,*p)
        if back is not None:
            # Chamfer return edges to avoid coplanar end faces on meeting wall runs.
            m=min(.004,(b-a)*.15,(h-z)*.15) if mat=='Frame' else 0
            q=[self.p(u,t,back) for u,t in [(a+m,z+m),(b-m,z+m),(b-m,h-m),(a+m,h-m)]]
            for i in range(4):face(self.group,mat,p[i],p[i-1],q[i-1],q[i])
    def jamb(self,mat,a,b,z,h,d,back):
        self.panel(mat,a,b,z,h,d,back)
        face(self.group,mat,*[self.p(u,t,back) for u,t in [(a,h),(b,h),(b,z),(a,z)]])
def horizontal(name,p,h,material='Roof',up=True):
 for poly in pieces(p):
  for tri in sh.constrained_delaunay_triangles(poly).geoms:
   if tri.area<1e-7:continue
   pts=list(tri.exterior.coords)[:-1]
   if tri.exterior.is_ccw!=up:pts.reverse()
   face(name,material,*[(x,y,h) for x,y in pts])
def walks(p,key):
 for poly in pieces(p):
  for line in [poly.exterior,*poly.interiors]:
   for a,b in zip(line.coords,list(line.coords)[1:]):
    l=np.linalg.norm(np.subtract(a,b))
    if l>.0001:yield Wall(key,*b,*unit(np.subtract(a,b))),l
def side(i,key):
 return Wall(key,*v[(i+1)%134],*-basis(i)[1][0])
def shell():
 for k,p in zones.items():
  h=high[k]
  horizontal(patch[k]+'_'+k,p,h)
  horizontal('Ceiling_'+k,p,S,'Soffit',False)
  for w,l in walks(p,'Returns_'+k):
   a=np.array(w.p(l/2,0,.001)[:2])
   if not ring.contains(Point(a)):continue
   h0=next((high[n] for n,b in zones.items() if b.contains(Point(a))),h)
   if h>h0:
    w.panel('Brick',0,l,h0,h-.17);w.panel('Cap',0,l,h-.17,h)
 for n,(p,par) in extras.items():
  h=level[n]
  horizontal(n+'_Upper',p,h,'Roof' if n in ['R06','R09','R13'] else 'Cap')
  for w,l in walks(p,n+'_Risers'):
   w.panel('Brick' if n in ['R06','R09'] else 'Fascia',0,l,level[par],h-.11)
   w.panel('Cap',0,l,h-.11,h)
  if n=='R17':
   for w,l in walks(p-zones['A'],n+'_RisersLow'):
    w.panel('Brick',0,l,level['R05'],level['R02'])
 # The mapped rim, including the short recess returns.
 for i,l in enumerate(length):
  k=owner(i);h=high[k]
  w=side(i,'Belt_'+k)
  if draft:w.panel('Fascia' if k in ['East','Towers','E1','E2'] else 'Brick',0,l,S,h)
  else:upper(w,l,i,k,h)
contacts=[]
def contact(key,p,kind,h):
 contacts.append([key,*np.round(p+origin,5),round(h,5),kind,round(grade(p),4),round(gt.query(p)[0],3)])
def posts():
 for i,stations in {109:[1.2,6.85,10.85,42.45,46.8,52.3,56.45],20:[1.45,5.55,11.05,15.45],106:[.76,5.27,9.78,14.29,18.8,23.31],103:[4.7,10.8,16.9,23,29.1,35.2,41.3,47.4,53.5,59.6,65.7,71.8],105:[.42],113:[.38,6.87]}.items():
  for j,s in enumerate(stations):
   key=f'P{i:03}_{j+1:02}';w=side(i,key)
   p=point(i,s,-.60);u=length[i]-s
   z=grade(p);contact(key,p,'pier toe',z)
   pier(w,key,u,z,i in (20,106,109))
def lettering(w,text,x,h,span,d,mat='Fascia'):
 font=bpy.data.curves.new(prefix+'Wayfinding','FONT')
 font.body=text;font.extrude=.008;font.resolution_u=4;font.align_x='CENTER';font.align_y='CENTER'
 obj=bpy.data.objects.new(prefix+'Type',font);scene.collection.objects.link(obj)
 mesh=bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
 pts=np.array([p.co[:] for p in mesh.vertices]);scale=span/np.ptp(pts[:,0])
 for tri in mesh.loop_triangles:
  if tri.area*scale**2>1e-8:face('Wayfinding',mat,*[w.p(x+u*scale,h+y*scale,d+scale*t) for u,y,t in pts[list(tri.vertices)]])
 bpy.data.objects.remove(obj,do_unlink=True);bpy.data.meshes.remove(mesh)
def pier(w,key,u,z,taper):
 a=.53 if taper else .31;b=.49 if taper else .39
 levels=[(z-.38,a,b),(z+.085,a,b),(S,.295 if taper else a,.32 if taper else b)]
 pts=[[w.p(u+x,h,-.60+y) for x,y in [(-l,-r),(l,-r),(l,r),(-l,r)]] for h,l,r in levels]
 for j in range(2):
  for i in range(4):face(key,'Column' if j else 'Cap',pts[j][i],pts[j][i-1],pts[j+1][i-1],pts[j+1][i])
 face(key,'Column',*pts[2][::-1]);face(key,'Cap',*pts[0])
 if key=='P106_06':
  w.panel('Ink',u-.285,u+.285,38.91,39.16,-.17,-.26)
  lettering(w,'B-Wing',u,39.071,.344,-.16)
  w.panel('Fascia',u-.076,u+.076,38.962,38.98,-.15)
  face(key,'Fascia',w.p(u+.06,38.927,-.15),w.p(u+.125,38.97,-.15),w.p(u+.06,39.01,-.15))
def entrance(w,l,name,center,span,caption):
 w.group=name
 a,b=center-span/2,center+span/2
 z=grade(np.array(w.p(center,0,0)[:2]))+.024
 w.panel('Brick',0,a,35.21,S);w.panel('Brick',b,l,35.21,S)
 w.panel('Column',a,b,35.21,z)
 w.panel('Steel',a,b,z,z+.025,.154,-.03)
 for suffix,x in [('L',a),('C',center),('R',b)]:contact(name+'_'+suffix,np.array(w.p(x,0,.06)[:2]),'door study',z+.025)
 w.panel('Vent',a,b,z+.025,S,.004)
 n=2 if span>4 else 1
 for x in np.linspace(a,b,n+1):w.panel('Bronze',x-.058,x+.058,z+.025,S,.101,.001)
 for h,h2 in [(z+2.17,z+2.27),(S-.078,S)]:w.panel('Bronze',a,b,h,h2,.108,.002)
 for j in range(n):
  c=a+span*(j+.5)/n
  for sign in (-1,1):
   x=c+.46*sign
   w.panel('Glass',x-.386,x+.386,z+.095,z+2.15,.038)
   for t in [x-.408,x+.408]:w.panel('Bronze',t-.047,t+.047,z+.025,z+2.17,.105,.005)
   for t,r in [(.025,.185),(.84,.21),(2.04,.13)]:w.panel('Bronze',x-.361,x+.361,z+t,z+t+r,.108,.001)
   u=c+.14*sign
   w.panel('Steel',u-.018,u+.018,z+.89,z+1.31,.182,.08)
  if caption and j==n-1:
   lettering(w,caption,c,S-.286,1.21,.052)
   lettering(w,'Classrooms',c,S-.49,.91,.052)
def details():
 # Recessed apertures and ceiling panel joints, located on soffit only.
 for i,stations,depths in [(91,[1.4,4.6,7.8],[1.1,3.56]),(106,[14,18,22],[3,7,11,14]),(109,[2,5,8],[1.3,3.4]),(109,[44,49,54],[1.8,5,9,13,16])]:
  for s in stations:
   for d in depths:
    x=point(i,s,-d)
    circle=Point(x).buffer(.077,quad_segs=4)
    if ring.contains(circle):horizontal('SoffitRecess',circle,S-.009,'Ink',False)
 for s in [1.35,3.6,5.85,8.1]:horizontal('LinkSeam',rect(91,s,s+.016,-4.61,-.01),S-.006,'Cap',False)
 # Pale bearing face on the inside of the northern return.
 w=side(103,'QuadsBearing');u=length[103]-3.74
 w.jamb('Column',u-.26,u+.26,36.35,S,-.09,-1.42)

def ground():
 for k,p in cores.items():
  for j,(w,l) in enumerate(walks(p,'Ground_'+k)):
   mid=np.array(w.p(l/2,0,0)[:2])
   i=min(range(134),key=lambda m:sh.LineString([v[m],v[(m+1)%134]]).distance(Point(mid)))
   z=grade(mid)
   if k=='Link':w.group='LinkReturn'
   if k=='A' and abs(project(109,mid)[1]+5)<.1:w.group='CourtEntry'
   if k=='A' and abs(project(109,mid)[0]-41.8)<.1:w.group='SignedFlank'
   if draft:w.panel('Wall',0,l,35.21,S)
   else:base(w,l,i,k,z,j,mid)
from detail import masonry,unwrap
def legend(i,s,h,span):
 w=side(i,'Legend_'+str(i))
 font=bpy.data.curves.new(prefix+'Name','FONT')
 font.body='LUCY STONE';font.extrude=.027;font.align_x='CENTER';font.align_y='CENTER';font.space_character=1.36
 obj=bpy.data.objects.new(prefix+'Type',font)
 scene.collection.objects.link(obj)
 mesh=bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
 pts=np.array([p.co[:] for p in mesh.vertices]);scale=span/np.ptp(pts[:,0])
 for tri in mesh.loop_triangles:
  if tri.area*scale**2<1e-7:continue
  face(w.group,'Ink',*[w.p(length[i]-s+x*scale,h+y*scale,.069+scale*d) for x,y,d in pts[list(tri.vertices)]])
 bpy.data.objects.remove(obj,do_unlink=True);bpy.data.meshes.remove(mesh)
def window(w,a,b,z,h,n,code,openvent=False):
 # Brick returns to the seal plane. A turned metal frame stands in front of each pane.
 for u in (a,b):
  w.panel('Bronze',u-.039,u+.039,z+.035,h-.035,-.032,-.173)
 for t in (z,h):
  w.panel('Bronze',a-.04,b+.04,t-.035,t+.035,-.025,-.182)
 w.panel('Steel',a-.065,b+.065,z-.071,z-.038,.057,-.18)
 w.panel('Seal',a,b,z,h,-.168)
 for j in range(n):
  u=a+(b-a)*j/n;r=a+(b-a)*(j+1)/n
  if j:w.panel('Bronze',u-.029,u+.029,z+.034,h-.034,-.048,-.163)
  color=['Glass','Glass','Pale','Glass','Vent','Glass','Linen','Pale'][(code+j)%8]
  if w.group=='Belt_Link':color='Pale' if j%3==1 else 'Glass'
  w.panel(color,u+.047,r-.047,z+.046,h-.046,-.137)
  if color=='Linen':
   for t in np.arange(z+.13,h-.06,.13):w.panel('Pale',u+.048,r-.048,t,t+.012,-.129)
  if openvent and j==0:
   # Outward bottom edge, observed high vent. Position uncertain.
   for x,y in [(u+.08,r-.08),(u+.042,u+.08),(r-.08,r-.042)]:
    face(w.group,'Vent' if y-x>.05 else 'Bronze',w.p(x,z+.05,.104),w.p(y,z+.05,.104),w.p(y,h-.05,-.115),w.p(x,h-.05,-.115))
def tier(w,l,i,k,z,h,row):
 pitch={20:3.72,109:3.62,27:3.65,103:3.55,106:3.56,93:4.22,100:4.2,91:4.55,102:4.85}.get(i,3.85)
 n=max(1,round(l/pitch))
 solid=l<2.7 or i in [49,50,53,57,58,68,74,87,88,89,90,94,95,98,101,107,108,110,111]
 if i in (91,102,108):
  w.panel('Brick',0,.18,z,h);w.panel('Brick',l-.18,l,z,h)
  w.panel('Spandrel',.18,l-.18,z,z+.085);w.panel('Spandrel',.18,l-.18,h-.085,h)
  window(w,.18,l-.18,z+.085,h-.085,5 if i!=108 else 1,3)
  return
 if solid or k=='Link':
  w.panel('Brick',0,l,z,h)
  return
 for j in range(n):
  x=l*j/n;y=l*(j+1)/n
  margin=min(.39,(y-x)*.114)
  a=x+margin;b=y-margin
  w.panel('Brick',x,a,z,h)
  w.panel('Brick',b,y,z,h)
  if j:w.panel('Brick',x-.16,x+.16,z+.01,h-.01,.123,-.005)
  sill=z+(.91 if k=='A' else 1.04 if k=='B' else .97)
  head=h-.15
  w.panel('Brick',a,b,head,h)
  tall=(k=='A' and (j%3!=1 or i==109)) or (i in (103,106,105) and j%2==0) or (i in (93,100) and j in [1,n-2])
  if tall:
   cut=b-min(.84,(b-a)*.32)
   w.panel('Brick',a,cut,z,sill)
   w.panel('Brick',cut,b,z,z+.15)
   w.panel('Spandrel',cut-.083,cut+.006,sill-.04,head,-.154)
   window(w,cut,b,z+.15,head,1,i+j+row)
   end=cut-.081
  else:
   w.panel('Brick',a,b,z,sill);end=b
  window(w,a,end,sill,head,max(1,round((end-a)/1.12)),i+2*j+row*3,i==109 and j==2 and row==1)
  # Four reveal faces close the actual aperture instead of a black backing sheet.
  for u,sign,bottom in [(a,-1,sill),(b,1,z+.15 if tall else sill)]:
   face(w.group,'Spandrel',*[w.p(u,t,d) for t,d in [(bottom,0),(bottom,-.024),(head,-.024),(head,0)][::sign]])
  face(w.group,'Spandrel',w.p(a,head,0),w.p(b,head,0),w.p(b,head,-.024),w.p(a,head,-.024))
def upper(w,l,i,k,h):
 bands=[(S,40.83),(h-1.03,h)] if h>42 else [(S,h)]
 if h>46:bands.insert(1,(43.19,44.25))
 for j,(a,b) in enumerate(bands):
  w.panel('Fascia',0,l,a,b-.072)
  w.panel('Cap',0,l,b-.072,b)
  if l>1.3:
   w.panel('Column',.012,l-.012,a+.026,a+.081,.044,-.016)
   w.panel('Fascia',.012,l-.012,a+.081,b-.085,.049,-.013)
   for u in np.linspace(0,l,max(1,round(l/5.2))+1)[1:-1]:w.panel('Cap',u-.009,u+.009,a+.085,b-.09,.052)
  if j:tier(w,l,i,k,bands[j-1][1],a,j-1)
 if i in (20,109,115):legend(i,{109:49.5,20:8.35,115:2.2}[i],40.28 if i==115 else 43.73,4.15 if i!=115 else 3.68)
 if i==20:
  w=side(i,'LoopRail')
  for u in np.linspace(l-16,l-.65,10):w.jamb('Bronze',u-.028,u+.028,h,h+.79,-.46,-.51)
  for a in (h+.43,h+.8):w.jamb('Bronze',l-16,l-.65,a-.026,a+.026,-.444,-.496)
def glazed(w,a,b,z,n,key,control=False):
 rail=z+.105;top=S-.14
 w.panel('Column',a,b,35.21,rail)
 w.panel('Bronze',a,b,top,S)
 if control:
  for suffix,u,t in [('_L',a,'jamb'),('_S',(a+b)/2,'sill'),('_R',b,'jamb')]:
   contact(key+suffix,np.array(w.p(u,0,.05)[:2]),t,rail)
 w.panel('Seal',a,b,rail,top)
 for j in range(n):
  x=a+(b-a)*j/n;y=a+(b-a)*(j+1)/n
  w.panel('Pale' if j%5!=2 else 'Glass',x+.048,y-.048,rail+.043,top-.05,.028)
  w.panel('Bronze',x,x+.036,rail,top,.105,.015)
  w.panel('Bronze',y-.036,y,rail,top,.105,.015)
 for t,d in [(rail,.04),(rail+.27,.062),(rail+.63,.05),(top-.055,.055)]:
  w.panel('Bronze',a,b,t,t+d,.093,.008)
 w.panel('Steel',a,b,rail-.052,rail,.128,.009)
def base(w,l,i,k,z,j,mid):
 key=f'G{i:03}_{j:02}'
 # Evaluate direction separately from the closest mapped edge at corners.
 if w.group=='CourtEntry':
  return entrance(w,l,'Classrooms',l*.49,2.65,'A-WING')
 if k=='Link' and abs(project(103,mid)[1]+1.98)<.02 and l>1.9:
  return entrance(w,l,'QuadsRecess',l/2,1.96,'')
 if k=='Towers' and abs(project(115,mid)[1]+2.07)<.02 and l>2:
  glazed(w,0,l,z,3,'WindowReturn');return
 if k=='Towers' and abs(project(114,mid)[1]+2.16)<.02 and l>7:
  return entrance(w,l,'LowCanopy',l*.54,5.72,'A-WING')
 if w.group=='SignedFlank':
  glazed(w,0,l,z,11,'Flank');return
 if k=='B' and ((i in (104,105,106)) or (i==103 and l>60)):
  n=max(1,round(l/4.25))
  for a in range(n):
   left=l*a/n;right=l*(a+1)/n
   pt=np.array(w.p((left+right)/2,0,0)[:2])
   if (i==103 and a>3 and a%3!=1) or (i==106 and a==0):
    w.panel('Brick',left,right,35.21,S)
   else:
    start=left+.145;end=right-.145
    for x,y in [(left,start),(end,right)]:w.panel('Brick',x,y,35.21,S)
    glazed(w,start,end,grade(pt),3,key+'_'+str(a),True)
  return
 if k=='Towers' and i==113 and l>6:
  glazed(w,0,l,z,6,key,True);return
 if w.group.startswith('Hold') or l<4 or k=='Link':
  w.panel('Brick',0,l,35.21,S);return
 # Secondary openings are deliberately restrained, uncertain locations are itemized in the plan.
 if i in (130,132,114,121,32,35,42,93,100,20,27,109,52,67,72):
  n=max(1,round(l/4.6))
  for t in range(n):
   x=t*l/n;y=(t+1)*l/n;a=x+.47;b=y-.47
   sill=S-.99
   w.panel('Brick',x,a,35.21,S);w.panel('Brick',b,y,35.21,S)
   w.panel('Brick',a,b,35.21,sill);w.panel('Brick',a,b,S-.17,S)
   
   window(w,a,b,sill,S-.17,max(2,round((b-a)/1.12)),t+1)
   if i==130:contact(key+'_'+str(t),np.array(w.p((a+b)/2,0,0)[:2]),'high light',sill)
 else:w.panel('Brick',0,l,35.21,S)

def assemble():
    for key,materials in groups.items():
        points=[];polys=[];indices=[]
        mesh=bpy.data.meshes.new(prefix+key)
        for index,(name,faces) in enumerate(materials.items()):
            mesh.materials.append(mats[name])
            for poly in faces:
                polys.append(list(range(len(points),len(points)+len(poly))))
                points.extend(poly);indices.append(index)
        p=np.array(points)
        pos=np.column_stack([p[:,:2]-[235,849],p[:,2]-35])
        center=pos.mean(axis=0)
        mesh.from_pydata((pos-center).tolist(),[],polys)
        mesh.polygons.foreach_set('material_index',np.array(indices,dtype='i'))
        if not draft:unwrap(mesh,p,polys,indices,materials)
        mesh.update()
        obj=bpy.data.objects.new(mesh.name,mesh)
        scene.collection.objects.link(obj);obj.parent=root;obj.location=center.tolist()
if not draft:masonry(bpy,mats['Brick'])
shell();posts();ground();details()
if not draft:table('contacts.csv','id E N H feature interpolated_H nearest_ground_m',contacts)
assemble()
if not draft:bpy.ops.wm.save_as_mainfile(filepath=str(R/'RUL_LSH.blend'),compress=True)
bpy.ops.export_scene.gltf(filepath=str(R/('.work/block.glb' if draft else 'model.glb')),export_format='GLB',export_yup=True,export_materials='EXPORT',export_texcoords=True,export_normals=True,export_extras=True,export_cameras=False,export_lights=False)

if not draft:
 from compact import compact
 compact(R/'model.glb')
