"""R5 additions in image-right, H, exterior depth. Start once from packed R4."""
import bpy,bmesh,numpy as np,json
from hashlib import sha256
from site_b import xyz, street, BASE
source=BASE.parent/'round-4'
assert sha256((source/'RUL_B.blend').read_bytes()).hexdigest()=='208f0b3ca4fce1043c0d035af4cc129b027f9ba1fad7e5b900aff9f97a225801'
bpy.ops.wm.open_mainfile(filepath=str(source/'RUL_B.blend'),load_ui=False)
bpy.context.preferences.filepaths.save_version=0
root=bpy.data.objects['RUL_B']
root['layer']='Building'
root['building']='B'
schedule=json.loads((source/'geometry.json').read_text())
schedule['input']=sha256((source/'model.glb').read_bytes()).hexdigest()
cap,trim,dark,glass,back,pearl='B_Cap','RUL_B_Satin','B_Gasket','B_ResidentialGlass','B_Spandrel','B_Door'
# The two obliques locate this bay by sequence. Survey before tying it to a corner.
center=20.18
depth=.61
span=3.96
schedule['relief']={'projected_bay_U':center,'depth_m':depth,'width_m':span,
  'court_extension_H':[44.035,47.255],'parking_shade_H':[45.331,48.551,51.771,58.211],
  'status':'Photo estimates. Elevation upper intervals are inherited background, in image-right offsets.'}

def edit(name):
    park=name=='Parking'
    o=bpy.data.objects['RUL_B_Rear_'+name]
    bm=bmesh.new()
    bm.from_mesh(o.data)
    uv=bm.loops.layers.uv.verify()
    old=len(bm.verts)
    e=schedule['elevations'][name]
    u0=e['origin']
    def point(x,h,d):
        u=u0-x if park else u0+x
        v=(54.659341+(u-1.624255)*(.026298/47.119004 if u<1.624255 else .043447/23.734382)+d
           if park else 39.206113-(u+19.327549)*.001749-d)
        return xyz([u,v,h])-np.array(o.location)
    def quad(m,coords,axes=(0,1)):
        f=bm.faces.new([bm.verts.new(point(*p)) for p in coords])
        f.material_index=o.data.materials.find(m)
        assert f.material_index>=0
        for loop,p in zip(f.loops,coords):
            loop[uv].uv=(p[axes[0]],p[axes[1]])
        return f
    def face(m,l,r,a,b,d):
        return quad(m,[(l,a,d),(r,a,d),(r,b,d),(l,b,d)])
    def box(m,l,r,a,b,lo,hi):
        assert r>l and b>a and hi>lo
        face(m,l,r,a,b,hi)
        face(m,r,l,a,b,lo)
        for x,y in [(l,r),(r,l)]:
            q=[(x,a,lo),(x,a,hi),(x,b,hi),(x,b,lo)]
            quad(m,q if x==l else q[::-1],(2,1))
        for h in (a,b):
            q=[(l,h,hi),(r,h,hi),(r,h,lo),(l,h,lo)]
            quad(m,q if h==b else q[::-1],(0,2))
    def shade(l,r,h,start,reach,stops):
        # Open gaps between blades. Independent brackets reach the glazing bars.
        for k in range(3):
            d=start+k*reach/3
            box(cap,l,r,h-.024,h+.013,d,d+reach*.246)
        for x in stops:
            box(trim,x-.019,x+.019,h-.075,h-.025,start-.122,start+reach-.012)
    def bank(l,r,a,b,columns,rails,d):
        face(back,l,r,a,b,d-.064)
        face(glass,l,r,a,b,d)
        for x in [l+.035,*columns,r-.035]:
            face(dark,x-.044,x+.044,a,b,d+.013)
            box(cap,x-.031,x+.031,a,b,d+.002,d+.067)
        for h in rails:
            face(dark,l,r,h-.042,h+.042,d+.018)
            box(cap,l,r,h-.032,h+.032,d+.005,d+.073)
    if park:
        # 1010. Single high-sill light just inside the outer vertical trim of the projection.
        # Cut the former end panel and reflect the adjacent tall unit about its own centre.
        # Keep the original end plinth and explicitly clip the wall at the new sill.
        ulight=center-1.04
        ref=e['windows'][0]
        w=ref['width']
        e['windows'].append(dict(ref,u=ulight))
        bm.verts.index_update()
        points=street([o.matrix_world@v.co for v in bm.verts])
        remove=[]
        clone=[]
        for f in list(bm.faces):
            p=points[[v.index for v in f.verts]]
            (left,_,low),(right,_,high)=p.min(0),p.max(0)
            m=o.data.materials[f.material_index].name
            if m=='RUL_B_RearAshlar' and left<ulight<right and low<31:
                remove.append(f)
                ll,rr=u0-ulight-w/2,u0-ulight+w/2
                for x,y,h in [(u0-right,ll,high),(ll,rr,ref['sill']),(rr,u0-left,high)]:
                    piece=face(m,x,y,low,h,0)
                    for loop,ab in zip(piece.loops,[(x,low),(y,low),(y,h),(x,h)]):
                        loop[uv].uv=(ab[0]/2.44,(ab[1]-35.24)/2.44)
            if left>13.96 and right<15.57 and low>35.89 and high<40.71:
                clone.append((m,p))
        assert len(remove)==1 and len(clone)>35
        for m,p in clone:
            coords=[(u0-ulight+u-ref['u'],h,v-54.659341-(u-1.624255)*.043447/23.734382) for u,v,h in p[::-1]]
            axes=np.argsort(np.ptp(coords,0))[-2:]
            quad(m,coords,axes)
        corners=list(remove[0].verts)
        assert all(len(v.link_faces)==1 for v in corners)
        bmesh.ops.delete(bm,geom=corners,context='VERTS')
        old-=4
    # Light metal reveals inside the lower ventilation inserts.
    def insert(l,r,a,b,d):
        face(dark,l,r,a,b,d)
        for x in (l+.019,r-.019):
            box(cap,x-.019,x+.019,a,b,d+.003,d+.036)
        for z in (a+.024,b-.024):
            box(cap,l+.038,r-.038,z-.024,z+.024,d+.002,d+.039)
    main=e['main']
    for s in [-1,1]:
        x=s*.105
        z=main['lip']
        box(pearl,x-.043,x+.043,z+.895,z+1.105,-.118,-.104)
        box(cap,x-.016,x+.016,z+.912,z+1.096,-.032,-.022)
        # Symmetric folded end returns to fascia, within old envelope.
        w=main['canopyWidth']/2-.245
        x=s*w
        box(cap,x-.063,x+.063,main['head']+.012,main['top']-.42,main['projection']-.154,main['projection']-.122)
    if not park:
        # Raised, opaque-backed extension of the three-light bank above the old cropped view.
        a,b=44.035,47.255
        box(trim,-3.89,1.777,a+.013,b+.023,-.006,.11)
        face('RUL_B_Terra',-3.39,-2.08,a,b,.125)
        face('B_BuffBrick',-3.89,-3.39,a,b,.125)
        box(pearl,-2.08,-1.74,a+.003,b+.018,.112,.179)
        for h in np.arange(a+.62,b,.62):
            face(trim,-2.08,-1.74,h,h+.012,.183)
        bank(-1.74,1.74,a,b,[-.74,.74],[44.12,44.73,45.475,45.835,47.211],.184)
        for x in [-1.74,1.74]:
            box(cap,x-.024,x+.024,a+.006,b+.015,.098,.258)
        box(cap,-1.774,1.774,b+.006,b+.054,-.016,.28)
        shade(-1.78,1.78,44.88,.258,.45,[-1.66,-.74,.74,1.66])
        insert(-1.664,-.801,45.51,45.80,.201)
    else:
        for h in schedule['relief']['parking_shade_H']:
            shade(-2.45,2.45,h,.147,.443,[-2.34,-1.46,-.24,.22,1.46,2.34])
        for l,r in [(-2.316,-1.517),(1.517,2.316)]:
            for a in [38.54,42.30,45.52,48.74,55.18]:
                insert(l,r,a,a+.275,-.09)
        # Five visible storey intervals. Preserve the separate highest brick tier above.
        x=u0-center
        l,r=x-span/2,x+span/2
        a,b=41.94,58.04
        cols=[l+.49,x,r-.49]
        bank(l,r,a,b,cols,[a+3.22*i+j for i in range(5) for j in [.17,.52,2.48]],depth)
        for edge in (l,r):
            s=1 if edge==r else -1
            pts=[(edge,a,0),(edge,a,depth),(edge,b,depth),(edge,b,0)]
            quad(glass,pts[::-1] if s==1 else pts,(2,1))
            box(cap,edge-.042,edge+.042,a,b,depth-.038,depth+.078)
            box(trim,edge-.027,edge+.027,a,b,-.028,.046)
        for h in (a,b):
            box(cap,l-.05,r+.05,h-.145,h+.146,-.02,depth+.084)
        for i in range(5):
            h=a+i*3.22
            for left,right in [(l+.54,x-.05),(x+.05,r-.54)]:
                insert(left,right,h+.215,h+.483,depth+.011)
            for edge in (l,r):
                box(cap,edge-.035,edge+.035,h+.48,h+.53,.002,depth-.036)
            if i:
                face(back,l,r,h-.43,h+.12,depth+.008)
                box(trim,l-.055,r+.055,h-.083,h-.014,-.013,depth+.35)
    bm.normal_update()
    bm.to_mesh(o.data)
    bm.free()
    o.vertex_groups.new(name='R5 • '+name).add(list(range(old,len(o.data.vertices))),1,'REPLACE')
    o['evidence']='Round 4 with R5 photo estimates. See HANDOFF.md'
    o.data.update()
for key in ('Court','Parking'):edit(key)
(BASE/'geometry.json').write_text(json.dumps(schedule,indent=2)+'\n')
bpy.ops.wm.save_as_mainfile(filepath=str(BASE/'RUL_B.blend'),compress=True)
