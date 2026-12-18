"""Parametric 4181 exterior. No site geometry or reference media."""
import sys, math
from collections import defaultdict
import bpy
import numpy as np
from frame import R,A,O,W,D,K,L,SOFFIT,ROOF,RIM,MAIN,END,TIP,NOTCH,ENTRY,legs,doors,grade,roof_forms,en,bounds
draft='--block' in sys.argv
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene
root=bpy.data.objects.new('RUL_RBS',None)
scene.collection.objects.link(root)
root['rutgers_id']='4181'
root['placement']='EPSG 6526 / NAVD88. Estimated road opening. See HANDOFF.md'
prefix='RUL_RBS_'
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
for name,c in [('Shell','e2e2dc'),('Silver','c8cfce'),('Pearl','eff0e9'),('Mist','d1d5d3'),('Grey','acb6b7'),('Bone','dbdad2')]:
    material(name,c,.32,.4)
for name,c,r,m in [('Structure','eeeae0',.37,.2),('Frame','45545a',.36,.55),('Edge','8c999b',.27,.68),
 ('Rib','bac4c5',.42,.43),('Reveal','293842',.67,.14),('Soffit','777771',.39,.3),('Shadow','182531',.73,0),
 ('Roof','c6c7bd',.87,0),('Stone','a4a09a',.76,0),('Warm','9a8b76',.72,0),('Red','b31c36',.37,.12),
 ('Slot','354c5a',.17,.4),('Glazing','517582',.15,.39),('Sky','71939f',.14,.44),('Blue','587986',.15,.39),
 ('Shade','456470',.23,.36),('Transom','68848a',.21,.41),('Veil','80a3a5',.20,.36)]:material(name,c,r,m)
material('Glass','68a3ac',.13,.31,.48)
material('EntryGlass','79b1b7',.11,.23,.35)
groups=defaultdict(lambda:defaultdict(list))
def face(group,mat,*points):
    groups[group][mat].append(points)
def box(group,mat,x,X,y,Y,z,Z):
    assert X>x and Y>y and Z>z,(group,mat,x,X,y,Y,z,Z)
    p=[(i,j,h) for h in (z,Z) for i,j in [(x,y),(X,y),(X,Y),(x,Y)]]
    for f in [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:face(group,mat,*[p[i] for i in f])
def beam(group,mat,a,b,r,segments=16,upper=None):
    a,b=np.array(a),np.array(b)
    n=b-a;n=n/np.linalg.norm(n)
    x=np.cross(n,[0,1,0] if abs(n[1])<.95 else [1,0,0]);x/=np.linalg.norm(x)
    y=np.cross(n,x)
    vec=[x*math.cos(t)+y*math.sin(t) for t in np.arange(segments)*(2*math.pi/segments)]
    start=[a+r*v for v in vec];end=[b+(upper or r)*v for v in vec]
    face(group,mat,*start[::-1]);face(group,mat,*end)
    for i in range(segments):face(group,mat,start[i-1],start[i],end[i],end[i-1])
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
            q=[self.p(u,t,back) for u,t in [(a,z),(b,z),(b,h),(a,h)]]
            for i in range(4):face(self.group,mat,p[i],p[i-1],q[i-1],q[i])
    def jamb(self,mat,a,b,z,h,d,back):
        self.panel(mat,a,b,z,h,d,back)
        face(self.group,mat,*[self.p(u,t,back) for u,t in [(a,h),(b,h),(b,z),(a,z)]])
    def curtain(self,a,b,z,h,cols,n,transparent=False,d=0,veil=False):
        if draft:self.panel('Glazing',a,b,z,h,d);return
        panes=['Glazing','Blue','Sky','Transom','Shade']
        if transparent:self.panel('Glass',a,b,z,h,d)
        for i in range(cols):
            u=a+(b-a)*i/cols;v=a+(b-a)*(i+1)/cols
            if not transparent:
                for j in range(n):
                    col=panes[(i*13+j*17+i*j)%len(panes)]
                    if veil:col=['Sky','Veil','Sky','Sky','Sky','Veil','Sky'][(5*i+j+(i//4))%7] if j%3!=0 else 'Transom'
                    self.panel(col,u,v,z+(h-z)*j/n,z+(h-z)*(j+1)/n,d)
            self.panel('Frame',max(a,u-.029),u+.029,z,h,d+.042,d-.015)
            if i%3==0:self.panel('Edge',max(a,u-.015),u+.015,z,h,d+.055)
        self.panel('Frame',b-.029,b,z,h,d+.042,d-.015)
        for j in range(n+1):
            y=z+(h-z)*j/n
            self.panel('Frame',a,b,max(z,y-.029),min(h,y+.029),d+.052,d-.03)
            if veil or (not transparent and n>=4):
                for k in range(1,3):
                    if j<n:
                        t=y+(h-z)*k/(n*3)
                        self.panel('Frame',a,b,t-.014,t+.014,d+.017)
    def slats(self,a,b,z,h):
        self.panel('Reveal',a,b,z,h,.045)
        for x in np.arange(a,b,.123):
            self.panel('Edge',x,min(b,x+.070),z,h,.102,.045)
        for x in np.linspace(a,b,max(2,round((b-a)/1.2))):
            self.panel('Silver',x-.02,x+.02,z,h,.113,.04)
        for t in np.linspace(z,h,4):self.panel('Rib',a,b,t-.024,t+.024,.118,.05)
    def bands(self,a,b,z,h,cols,n,seed):
        if draft:self.panel('Shell',a,b,z,h);return
        # Stagger returns. Dark channels and separate face panels have actual reveal depth.
        self.panel('Reveal',a,b,z,h,-.143)
        for u in [a,b-.026]:self.panel('Rib',u,u+.026,z,h,.014,-.15)
        rng=np.random.default_rng(seed)
        for i in range(cols):
            u=a+(b-a)*i/cols;v=a+(b-a)*(i+1)/cols
            j=0
            while j<n:
                k=min(n,j+int(rng.choice([1,1,1,1,2,2])))
                y=z+(h-z)*j/n;top=z+(h-z)*k/n
                col=str(rng.choice(['Pearl','Silver','Shell','Bone','Mist','Shell']))
                slot=rng.random()<.34 and j>0 and j<n-1
                dep=float(rng.choice([.0,.025,.07,.105]))
                if slot:
                    edge=y+.215
                    self.panel('Slot',u+.015,v-.015,y+.01,edge,-.099,-.142)
                    self.panel('Edge',u,v,edge-.012,edge+.008,dep+.012,-.115)
                    y=edge
                self.panel(col,u+.009,v-.009,y+.009,top-.009,dep,-.144)
                j=k
def make():
    # Rectangular soffit panels follow the two legs of the projected L.
    for x,X,y,Y in [(0,W,0,D),(0,K,D,L)]:
        face('Underside','Soffit',(x,y,SOFFIT),(x,Y,SOFFIT),(X,Y,SOFFIT),(X,y,SOFFIT))
        if not draft:
            for i in np.arange(x+.15,X,1.52):box('Underside','Frame',i,i+.017,y,Y,SOFFIT-.013,SOFFIT)
            for i in np.arange(y+.11,Y,3.04):box('Underside','Frame',x,X,i,i+.016,SOFFIT-.015,SOFFIT)
    # GIS ring is clockwise. Split the roof into two polygons meeting at the elbow.
    for f in [[2,1,0,7],[2,7,6,5,4,3]]:
        face('Roof','Roof',*[(bounds[i,0],bounds[i,1],ROOF) for i in f])
    for i in range(8):
        p,q=bounds[(i+1)%8],bounds[i];v=q-p;d=np.linalg.norm(v)
        w=Wall('Roof',*p,*(v/d))
        w.jamb('Silver',0,d,ROOF-.08,RIM,.002,-.19)
    for i,(x,y,u,v) in enumerate(legs,1):
        h=grade(x,y);p=np.array([x,y,h]);q=np.array([u,v,SOFFIT]);unit=(q-p)/np.linalg.norm(q-p)
        name=f'Incline_{i:02}'
        beam(name,'Structure',p+unit*.24,q+unit*.16,.323,24,.37)
        beam(name,'Structure',p-[0,0,.11],p+[0,0,.36],.295,20)
        if not draft:
            beam(name,'Silver',q-unit*.18,q+unit*.025,.404,24)
            box(name,'Structure',x-.085,x+.085,y-.37,y+.37,h-.085,h+.55)
            beam(name,'Rib',(x-.34,y,h+.30),(x+.34,y,h+.30),.115,20)
    for key,(lim,coef,count) in roof_forms().items():
        x,X,y,Y=lim
        def z(a,b):return coef[0]*a+coef[1]*b+coef[2]
        group='Monitor_'+key
        corners=[(x,y),(X,y),(X,Y),(x,Y)]
        face(group,'Silver',*[(a,b,z(a,b)) for a,b in corners])
        for j,(a,b) in enumerate(corners):
            u,v=corners[(j+1)%4]
            face(group,'Mist',(a,b,ROOF),(u,v,ROOF),(u,v,z(u,v)),(a,b,z(a,b)))
            if draft:continue
            count=math.ceil(math.hypot(u-a,v-b)/.33)
            for t in np.arange(count)/count:
                l=a+t*(u-a);r=b+t*(v-b)
                box(group,'Rib',l-.021,l+.021,r-.021,r+.021,ROOF,z(l,r)-.055)
    box('Roof_Upstands','Grey',24.17,27.28,47.6,97.8,ROOF,62.786)
    box('Roof_Upstands','Mist',9.8,14.12,91.98,98.66,ROOF,62.829)
    box('Roof_Upstands','Rib',10.15,22.25,45.35,46.46,ROOF,64.095)
    # Base and high-level skins. The parking wall and far end remain provisional.
    f=Wall('F001',0,0,1,0)
    f.bands(0,W,SOFFIT,ROOF-.08,18,16,41)
    f.bands(END,W,NOTCH,SOFFIT,5,31,516)
    f.bands(END,TIP,35.58,NOTCH,4,11,390)
    w=Wall('F002_003',0,L,0,-1)
    w.bands(0,L,SOFFIT,ROOF-.08,22,16,82)
    w.bands(0,L-MAIN,40.76,SOFFIT,12,30,888)
    w.bands(0,L-MAIN,36.25,40.76,12,10,74)
    # The end recess stays open. Ground and upper glazing use different planes.
    f=Wall("F000",W,0,0,1)
    f.curtain(0,D,NOTCH,ROOF-.08,10,12,veil=True)
    f=Wall('Small_Inner',END,D,0,-1)
    f.curtain(0,D,35.72,SOFFIT,10,10)
    f=Wall('F007',W,D,-1,0)
    f.curtain(0,W-K,SOFFIT,ROOF-.08,26,4,veil=True)
    f.curtain(0,W-END,NOTCH,SOFFIT,12,8,veil=True)
    f.curtain(W-TIP,W-END,35.80,NOTCH,10,3,veil=True)
    f=Wall('F000',W,0,0,1)
    f.curtain(0,D,NOTCH,ROOF-.08,12,12,veil=True)
    box('Recess','Soffit',TIP,W,0,D,NOTCH-.05,NOTCH)
    f=Wall('F004',K,L,-1,0)
    f.curtain(0,K,42.33,ROOF-.08,16,10,veil=True)
    f.curtain(1.24,K,36.20,42.33,15,3,veil=True)
    f=Wall('F005_006',K,0,0,1)
    f.curtain(D,L,SOFFIT,ROOF-.08,40,4,veil=True)
    f.curtain(MAIN,L,42.33,SOFFIT,28,7,veil=True)
    f.curtain(MAIN,64.8,36.30,42.33,10,3,veil=True)
    f.curtain(64.8,L,36.37,42.33,19,3,d=-1.24)
    box('Long_Return','Soffit',K-1.3,K,64.8,L,42.26,42.33)
    box('Long_Return','Edge',K-1.25,K,L-.14,L-.04,36.29,42.26)
    if not draft:
        f.slats(56.9,64.8,36.80,42.24)
        f.slats(MAIN,57.1,52.09,54.86)
        for y in np.linspace(67.25,L-.65,6):beam('Long_Return','Structure',(K-.28,y,36.38),(K-.28,y,42.3),.17,16)
        f.panel('Shadow',64.88,94.4,41.39,42.08,-.23,-1.25)
    f=Wall('Lobby',0,MAIN,1,0)
    f.curtain(0,K,41.28,SOFFIT,20,7,True)
    f.curtain(0,16.58,36.35,41.28,10,3,True)
    f.curtain(24.02,K,36.35,41.28,5,3,True)
    if not draft:
        f.panel('Shade',0,K,36.35,SOFFIT,-2.0)
        for z in [40.24,45.03,49.71,53.1]:f.panel('Frame',0,K,z-.125,z+.125,-.27,-.52)
        for x in [0,8.29,16.58,24.02,K]:
            f.panel('Edge',x,x+.27,36.36,SOFFIT,-.245,-.46)
        for x,t in [(0,8.29),(8.29,16.58),(16.58,24.02),(24.02,K)]:
            for j in range(2):
                if j==0 and x==16.58:continue
                z=36.64+8.56*j
                for a,b in [(x,t),(t,x)]:beam('Lobby_Braces','Silver',(a,MAIN+.49,z),(b,MAIN+.49,z+8.56),.178,8)
        for y in [1,4,7,10,13,16,19]:
            for x in np.arange(1.2,83,4.5):
                if x>END or any(math.hypot(x-u,y-v)<.72 for _,_,u,v in legs):continue
                beam('Recess_Lights','Bone',(x,y,SOFFIT-.032),(x,y,SOFFIT+.01),.112,12)
    entrance()
def entrance():
    for w,a,b,z,h,subset in [(Wall('Lobby_Entry',0,45.35,1,0),16.58,24.02,ENTRY,41.28,doors[:2]),
                              (Wall('Beck_Recess',TIP,0,0,1),0,D,36.125,NOTCH-.05,doors[2:])]:
        w.jamb('Stone',a,b,z-.54,z,.055,-.24)
        if draft:
            w.panel('Glazing',a,b,z,h)
            continue
        w.panel('Shade',a,b,z-.05,h,-1.38)
        w.curtain(a,b,z+2.49,h,round((b-a)/1.42),2,True)
        last=a
        for name,x,y,dx,dy,width,_ in subset:
            center=x if dx else y
            left,right=center-width/2,center+width/2
            w.curtain(last,left,z,z+2.49,max(1,round((left-last)/1.44)),1,True)
            last=right
            for u in (left,right):w.jamb('Silver',u-.046,u+.046,z,z+2.49,.09,-.16)
            w.jamb('Edge',left,right,z+2.39,z+2.49,.091,-.16)
            for i in range(1+dx):
                l=left+.05+i*(width-.1)/(1+dx);r=left+.05+(i+1)*(width-.1)/(1+dx)
                w.panel('EntryGlass',l,r,z+.02,z+2.39,-.064)
                for u in [l+.03,r-.03]:w.jamb('Rib',u-.028,u+.028,z+.02,z+2.39,-.018,-.089)
                for t,size in [(.018,.19),(1.01,.075),(2.304,.084)]:w.jamb('Edge',l,r,z+t,z+t+size,-.011,-.10)
                u=l+.14 if i else r-.14
                beam(w.group,'Silver',w.p(u,z+.78,.104),w.p(u,z+1.46,.104),.019,10)
                for t in [.83,1.41]:beam(w.group,'Rib',w.p(u,z+t,.104),w.p(u,z+t,-.07),.019,8)
        w.curtain(last,b,z,z+2.49,max(1,round((b-last)/1.4)),1,True)
    for x in [16.58,24.02]:box('Lobby_Entry','Edge',x-.056,x+.056,45,45.35,ENTRY-.24,41.28)
    box('Lobby_Entry','Silver',16.51,24.09,44.58,45.41,39.49,39.64)
    box('Long_Return','Frame',K-1.24,K,64.69,64.8,36.3,42.31)
    if draft:return
    # Narrow anchors for the free-standing letters across the transom.
    for h in [40.37,40.68]:
        box('Lobby_Entry','Frame',16.70,23.90,44.956,44.984,h,h+.016)
        for x in np.linspace(16.6,24,6):box('Lobby_Entry','Edge',x-.018,x+.018,44.969,45.37,h-.015,h+.031)
    # Editable sign wording. Generate real outlines from Blender's built-in type.
    font=bpy.data.curves.new(prefix+'Legend','FONT')
    font.body='RUTGERS BUSINESS SCHOOL'
    font.align_x='CENTER';font.align_y='CENTER';font.space_character=1.065
    obj=bpy.data.objects.new(prefix+'Type',font)
    scene.collection.objects.link(obj)
    mesh=bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    pts=np.array([v.co[:] for v in mesh.vertices])
    s=7.12/np.ptp(pts[:,0])
    for t in mesh.loop_triangles:
        if t.area*s*s < 1e-7:continue
        face('Lettering','Red',*[(20.3+s*pts[j,0],44.953,40.53+s*pts[j,1]) for j in t.vertices])
    bpy.data.objects.remove(obj,do_unlink=True);bpy.data.meshes.remove(mesh)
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
        pos=np.column_stack([en(p[:,:2])-[155235,187849],p[:,2]-35])
        center=pos.mean(axis=0)
        mesh.from_pydata((pos-center).tolist(),[],polys)
        mesh.polygons.foreach_set('material_index',np.array(indices,dtype='i'))
        mesh.update()
        obj=bpy.data.objects.new(mesh.name,mesh)
        scene.collection.objects.link(obj);obj.parent=root;obj.location=center.tolist()
make()
assemble()
if not draft:bpy.ops.wm.save_as_mainfile(filepath=str(R/'RUL_RBS.blend'),compress=True)
bpy.ops.export_scene.gltf(filepath=str(R/('.work/block.glb' if draft else 'model.glb')),export_format='GLB',export_yup=True,export_materials='EXPORT',export_texcoords=False,export_normals=True,export_extras=True,export_cameras=False,export_lights=False)
