"""Parametric 4181 exterior. No site geometry or reference media."""
import sys, math
from collections import defaultdict
import bpy
import numpy as np
from frame import R,A,O,W,D,K,L,SOFFIT,ROOF,RIM,MAIN,END,TIP,NOTCH,ENTRY,legs,doors,grade,roof_forms,en,bounds
BECK_BAYS=12  # C410 between pale corner trims, editable single grid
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
    material(name,c,.36 if name in ('Pearl','Shell') else .41,.46)
for name,c,r,m in [('Structure','eeeae0',.37,.2),('Frame','45545a',.36,.55),('Edge','8c999b',.27,.68),
 ('Rib','bac4c5',.42,.43),('Reveal','293842',.67,.14),('Soffit','c6bfae',.51,.28),('Shadow','182531',.73,0),
 ('Roof','c6c7bd',.87,0),('Stone','a4a09a',.76,0),('Warm','9a8b76',.72,0),('Red','b31c36',.37,.12),
 ('Seal','202b30',.68,.02),('Slot','304252',.22,.43),('Glazing','517582',.15,.39),('Sky','71939f',.14,.44),('Blue','587986',.15,.39),
 ('Shade','456470',.23,.36),('Transom','426479',.18,.44),('Veil','53798f',.16,.43)]:material(name,c,r,m)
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
            # Chamfer return edges to avoid coplanar end faces on meeting wall runs.
            m=min(.004,(b-a)*.15,(h-z)*.15) if mat=='Frame' else 0
            q=[self.p(u,t,back) for u,t in [(a+m,z+m),(b-m,z+m),(b-m,h-m),(a+m,h-m)]]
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
                    if veil:
                        # C410/C412/C426 read as continuous glazing, with dark slab lines.
                        col='Transom' if j%3==0 else 'Veil' if j%3==2 else 'Sky'
                    self.panel(col,u,v,z+(h-z)*j/n,z+(h-z)*(j+1)/n,d)
            self.panel('Frame',max(a,u-.029),u+.029,z,h,d+.042,d-.015)
            if i%3==0:self.panel('Edge',max(a,u-.015),u+.015,z,h,d+.055)
        self.panel('Frame',b-.029,b,z,h,d+.042,d-.015)
        for j in range(n+1):
            y=z+(h-z)*j/n
            self.panel('Frame',a,b,max(z,y-.029),min(h,y+.029),d+.052,d-.03)
            if veil and j%3==0 and j>0 and j<n:
                self.panel('Seal',a,b,y-.051,y+.051,d+.007)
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
    def bands(self,a,b,z,h,n,slots):
        if draft:self.panel('Shell',a,b,z,h);return
        # C416: returns turn back toward the glass at dark horizontal reveals.
        self.panel('Reveal',a,b,z,h,-.122)
        pitch=(h-z)/n
        for j in range(n):
            hi=h-j*pitch;lo=hi-pitch
            # The rows above and below a dark strip carry a different fold.
            depth=.102 if j+1 in slots else .046 if j in slots else .016
            if self.group=='F002_003' and z>=40.76 and j+1 in slots:depth=.138
            col='Shell' if j+1 in slots else 'Mist' if j in slots else 'Pearl'
            u,v=a+.007,b-.007
            if j in slots:
                bottom=hi-(.207 if self.group=='F002_003' and z>=40.76 else .163)
                self.panel('Slot',u,v,bottom,hi-.007,-.088,-.12)
                if self.group=='F002_003' and z>=40.76:
                    for t in [.057,.119]:
                        self.panel('Grey',u+.009,v-.009,bottom+t,bottom+t+.013,-.022,-.087)
                self.panel('Edge',u,v,bottom-.019,bottom,.023,-.095)
                hi=bottom-.02
            # Sloping lower arris and a folded hem. Actual joints, no shadow map in the asset.
            self.panel(col,u,v,lo+.029,hi-.006,depth,-.121)
            lip=depth+.014
            face(self.group,'Silver',self.p(u,lo+.006,lip),self.p(v,lo+.006,lip),
                 self.p(v,lo+.029,depth),self.p(u,lo+.029,depth))
            face(self.group,'Edge',self.p(u,lo+.006,-.12),self.p(v,lo+.006,-.12),
                 self.p(v,lo+.006,lip),self.p(u,lo+.006,lip))
def make():
    # Rectangular soffit panels follow the two legs of the projected L.
    for x,X,y,Y in [(0,W,0,D),(0,K,D,L)]:
        face('Underside','Soffit',(x,y,SOFFIT),(x,Y,SOFFIT),(X,Y,SOFFIT),(X,y,SOFFIT))
        if not draft:
            for i in np.arange(x+.15,X,1.52):box('Underside','Frame',i,i+.017,y,Y,SOFFIT-.013,SOFFIT)
            for i in np.arange(y+.11,Y,3.04):box('Underside','Frame',x,X,i,i+.016,SOFFIT-.015,SOFFIT)
    # 0985/86 and 0989. Narrow longitudinal seams within the larger soffit grid.
    for j in range(1,int(END/.19)):
        if j%8:
            x=.15+j*.19
            if x<END:face('SoffitFolds','Edge',(x,0,SOFFIT-.005),(x,D,SOFFIT-.005),(x+.011,D,SOFFIT-.005),(x+.011,0,SOFFIT-.005))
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
        # Keep the original full member for side clearance. Bands are coaxial.
        if i in [9,10]:
            mid=p+(q-p)*(.575 if i==9 else .59)
            for off in [-.075,.075]:
                beam(f'Sleeve_{i:02}','Rib',mid+unit*off,mid+unit*(off+.036),.369,32)
            beam(f'Sleeve_{i:02}','Bone',mid-unit*.073,mid+unit*.076,.358,32)
        if i>=8:
            # Folded pale cladding at foot. The pivot remains inside its existing envelope.
            beam(f'Sleeve_{i:02}','Bone',p+[0,0,.012],p+[0,0,.31],.32,24,.306)
            beam(f'Sleeve_{i:02}','Edge',p+[0,0,.005],p+[0,0,.029],.326,24)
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
    # R02 section follows the two transverse clusters. No new screen.
    from frame import trim_profile
    y,Y=47.4,97.85
    for (a,z),(b,h) in zip(trim_profile,trim_profile[1:]):
        face('Trim_R02','Grey',(a,y,z),(b,y,h),(b,Y,h),(a,Y,z))
        for t,rev in [(y,False),(Y,True)]:
            pts=[(a,t,ROOF),(b,t,ROOF),(b,t,h),(a,t,z)]
            face('Trim_R02','Grey',*(pts[::-1] if rev else pts))
    for i in (0,-1):
        a,z=trim_profile[i]
        pts=[(a,y,ROOF),(a,Y,ROOF),(a,Y,z),(a,y,z)]
        face('Trim_R02','Grey',*(pts if i else pts[::-1]))
    box('Roof_Upstands','Mist',9.8,14.12,91.98,98.66,ROOF,62.829)
    box('Roof_Upstands','Rib',10.15,22.25,45.35,46.46,ROOF,64.095)
    # Base and high-level skins. The parking wall and far end remain provisional.
    from elevations import panels
    front=Wall('F001',0,0,1,0)
    parking=Wall('F002_003',0,L,0,-1)
    for side,a,b,z,h,n,slots,basis,confidence in panels():
        if side=='SW':front.bands(a,b,z,h,n,slots)
        else:parking.bands(L-b,L-a,z,h,n,slots)
    # Folded edge trims finish short of the glass plane. Their side returns
    # sit inside the corner extrusions, never on top of a pane.
    for wall,a,b,z,h in [(front,0,W,SOFFIT,ROOF-.08),(front,END,W,NOTCH,SOFFIT),
                         (front,END,TIP,35.58,NOTCH),(parking,0,L,SOFFIT,ROOF-.08),
                         (parking,0,L-MAIN,36.25,SOFFIT)]:
        for u in [a+.003,b-.041]:wall.panel('Rib',u,u+.038,z,h,.121,-.124)
    # The end recess stays open. Ground and upper glazing use different planes.
    f=Wall('Small_Inner',END,D,0,-1)
    f.curtain(0,D,35.72,SOFFIT,10,10)
    f=Wall('F007',W,D,-1,0)
    f.curtain(0,W-K,SOFFIT,ROOF-.08,26,4,veil=True)
    f.curtain(0,W-END,NOTCH,SOFFIT,12,8,veil=True)
    f.curtain(W-TIP,W-END,35.80,NOTCH,10,3,veil=True)
    f=Wall('F000',W,0,0,1)
    f.curtain(0,D,NOTCH,ROOF-.08,BECK_BAYS,12,veil=True)
    # Pale head, sill and corner trim visible from Beck. Isolated onto narrow
    # support zones in front of the existing perimeter mullions.
    for a,b in [(0,.132),(D-.132,D)]:
        f.panel('Silver',a,b,NOTCH,ROOF-.08,.083,.014)
    for z,h in [(NOTCH,NOTCH+.105),(ROOF-.22,ROOF-.08)]:
        f.panel('Rib',.132,D-.132,z,h,.084,.014)
    box('Recess','Soffit',TIP,W,0,D,NOTCH-.05,NOTCH)
    # 0983/84 reveal soffit, fascia, inset rectangular light trims and vertical return.
    for y in np.linspace(.1,D-.1,13):
        box('BeckReveal','Frame',TIP+.15,W-.05,y-.012,y+.012,NOTCH-.065,NOTCH-.049)
    for x in np.linspace(TIP+.14,W-.12,4):
        box('BeckReveal','Edge',x-.012,x+.012,0,D,NOTCH-.071,NOTCH-.05)
    for y in np.linspace(.89,D-.89,7):
        box('BeckReveal','Frame',TIP+1.74,TIP+2.07,y-.115,y+.115,NOTCH-.073,NOTCH-.048)
        box('BeckReveal','Bone',TIP+1.765,TIP+2.045,y-.096,y+.096,NOTCH-.078,NOTCH-.073)
    for y in [0,D-.155]:
        box('BeckReveal','Shell',TIP+.122,TIP+.248,y,y+.155,36.03,NOTCH-.075)
    # 0983 narrow bright horizontal fins. Their returns remain outside the single pane grid.
    for j in range(1,36):
        if j%3==0:continue
        z=NOTCH+j*(ROOF-.08-NOTCH)/36
        f.panel('Rib',.14,D-.14,z-.009,z+.01,.074,.018)
    f=Wall('F004',K,L,-1,0)
    f.curtain(0,K,42.33,ROOF-.08,16,10,veil=True)
    f.curtain(1.24,K,36.20,42.33,15,3,veil=True)
    f=Wall('F005_006',K,0,0,1)
    f.curtain(D,L,SOFFIT,ROOF-.08,40,4,veil=True)
    f.curtain(MAIN,L,42.33,SOFFIT,28,7,veil=True)
    f.curtain(MAIN,64.69,36.30,42.33,10,3,veil=True)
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
    f.curtain(0,16.524,36.35,41.28,10,3,True)
    f.curtain(24.076,K,36.35,41.28,5,3,True)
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
        w.curtain(a+(.056 if w.group=='Lobby_Entry' else 0),b-(.056 if w.group=='Lobby_Entry' else 0),z+2.49,h,round((b-a)/1.42),2,True)
        last=a+(.056 if subset[0][0].startswith("Lobby") else 0)
        for name,x,y,dx,dy,width,_ in subset:
            center=x if dx else y
            left,right=center-width/2,center+width/2
            w.curtain(last,left-.046,z,z+2.49,max(1,round((left-last)/1.44)),1,True)
            last=right+.046
            for u in (left,right):w.jamb('Silver',u-.046,u+.046,z,z+2.49,.09,-.16)
            w.jamb('Edge',left+.046,right-.046,z+2.39,z+2.49,.09,-.16)
            for i in range(1+dx):
                l=left+.05+i*(width-.1)/(1+dx);r=left+.05+(i+1)*(width-.1)/(1+dx)
                w.panel('EntryGlass',l+.059,r-.059,z+.19,z+2.315,-.064)
                for u in [l+.03,r-.03]:w.jamb('Rib',u-.028,u+.028,z+.02,z+2.39,-.018,-.089)
                for t,size in [(.018,.19),(1.01,.075),(2.304,.084)]:w.jamb('Edge',l,r,z+t,z+t+size,-.011,-.10)
                for a,b in [(l+.058,l+.072),(r-.072,r-.058)]:
                    w.panel('Seal',a,b,z+.208,z+2.304,-.026,-.071)
                for t in [.208,.995,1.085,2.29]:
                    w.panel('Seal',l+.072,r-.072,z+t,z+t+.014,-.026,-.071)
                u=l+.14 if i else r-.14
                beam(w.group,'Silver',w.p(u,z+.78,.104),w.p(u,z+1.46,.104),.019,10)
                for t in [.83,1.41]:beam(w.group,'Rib',w.p(u,z+t,.104),w.p(u,z+t,-.07),.019,8)
        w.curtain(last,b-(.056 if dx else 0),z,z+2.49,max(1,round((b-last)/1.4)),1,True)
    for x in [16.58,24.02]:box('Lobby_Entry','Edge',x-.056,x+.056,45,45.35,ENTRY-.24,41.28)
    box('Lobby_Entry','Silver',16.51,24.09,44.58,45.41,39.49,39.64)
    box('Long_Return','Frame',K-1.24,K,64.69,64.8,36.3,42.31)
    if draft:return
    # Narrow anchors for the free-standing letters across the transom.
    for h in [40.427,40.609]:
        box('Lobby_Entry','Frame',16.70,23.90,44.939,44.984,h,h+.016)
        for x in np.linspace(16.78,23.82,6):box('Lobby_Entry','Edge',x-.018,x+.018,44.969,45.37,h-.015,h+.031)
    # Editable sign wording. Generate real outlines from Blender's built-in type.
    font=bpy.data.curves.new(prefix+'Legend','FONT')
    font.body='RUTGERS BUSINESS SCHOOL'
    font.extrude=.034
    font.align_x='CENTER';font.align_y='CENTER';font.space_character=1.065
    obj=bpy.data.objects.new(prefix+'Type',font)
    scene.collection.objects.link(obj)
    mesh=bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    pts=np.array([v.co[:] for v in mesh.vertices])
    s=7.12/np.ptp(pts[:,0])
    for t in mesh.loop_triangles:
        if t.area*s*s < 1e-7:continue
        face('Lettering','Red',*[(20.3+s*pts[j,0],44.922-s*pts[j,2],40.53+s*pts[j,1]) for j in t.vertices])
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
