"""North-up local review and 1:1 export cuts, drawn from raster and triangle positions."""
from form import *
from contact import *
from cloud import cloud
from PIL import ImageDraw,ImageFont
import rasterio
ink='#182d3d'
teal='#016f68'
brick='#9c4832'
plum='#803e68'
gold='#ffbb60'
paper='#f7f6f1'
def font(n,bold=False):
    return ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial'+(' Bold' if bold else '')+'.ttf',n)
def txt(x,y,t,n=22,c=ink,b=False,anchor='la'):
    d.text((x,y),t,fill=c,font=font(n,b),anchor=anchor,spacing=9)
def tag(p,t,color=ink,n=18):
    x,y=p
    f=font(n,True)
    w=f.getlength(t)*.5+8
    d.rounded_rectangle((x-w,y-n*.8,x+w,y+n*.8),5,color)
    txt(x,y,t,n,'white',True,'mm')
def route(points,color,w=5):
    d.line(points,ink,width=w+4,joint='curve')
    d.line(points,color,width=w,joint='curve')
def arrow(a,b,col):
    route([a,b],col)
    x=np.array(b)-np.array(a)
    u=x/np.linalg.norm(x)
    v=np.array([-u[1],u[0]])
    d.polygon([b,tuple(b-21*u+10*v),tuple(b-21*u-10*v)],col)
mesh=list(read(ROOT/'model.glb',lambda n:True))
im=Image.new('RGB',(1640,1140),paper)
d=ImageDraw.Draw(im)
txt(42,26,'4147    /    James Dickson Carr Library',38,ink,True)
txt(44,83,'Entrance registration     •     Grid north up     •     EPSG 6526 metres     •     17 Dec 2026',22)
x0,y0=155233,187615
S=7.4
def pix(pt):return (int(42+S*(pt[0]-x0)),int(133+S*(y0-pt[1])))
def loc(p):return pix(grid(p))
with rasterio.open(TOP/'phase-1a/cache/H8D8_SE.tif') as r:
    assert r.crs.to_epsg()==6527
    x,y=np.meshgrid(x0+np.arange(984)/S,y0-np.arange(940)/S)
    win=rasterio.windows.from_bounds(x.min()*3937/1200,y.min()*3937/1200,x.max()*3937/1200,y.max()*3937/1200,r.transform).round_offsets().round_lengths()
    a=r.read([1,2,3],window=win)
    py,px=rasterio.transform.rowcol(r.window_transform(win),x.ravel()*3937/1200,y.ravel()*3937/1200)
    rgb=a[:,np.clip(py,0,a.shape[1]-1),np.clip(px,0,a.shape[2]-1)].T.reshape(*x.shape,3)
    im.paste(Image.fromarray(np.uint8(np.clip(rgb*(237/65535),0,255))),(42,133))
# Actual R01 perimeter vertices in yellow over the mapped white ring.
deck=next(t for n,m,t in mesh if n.endswith('R01_Deck'))
q=deck[:8,1,:2]
d.line([pix(p) for p in en],'white',7)
d.line([loc(p) for p in [*q,q[0]]],'#efd855',3)
for j,p in enumerate(en[:-1]):
    x,y=pix(p)
    d.ellipse((x-5,y-5,x+5,y+5),ink)
    off=[(23,15),(22,13),(22,15),(16,24),(-3,27),(-23,-6),(-4,-24),(24,0)][j]
    tag((x+off[0],y+off[1]),str(j),ink,15)
for w,a,b,col in [(ne,door,step,'#1be6c5'),(nw,.38*L,step,gold)]:
    route([loc(w.pos(a+j,-b)) for j in (-2.1,2.1)],col,9)
    arrow(loc(w.pos(a,10)),loc(w.pos(a,-b+.8)),col)
tag(loc(ne.pos(door,13)),'A   /   F006',teal)
tag(loc(nw.pos(.38*L,14)),'B   /   F005',brick)
tag((155,350),'Dining   4176')
tag((708,174),'Student Center   4160')
tag((901,907),'Toward Tillett  SE')
tag(loc([19,-6]),'SW   /   low spur')
tag(loc([W+10,12]),'SE')
tag(loc([20,23]),'CARR   4147')
tag((895,430),'Book sculpture')
arrow((872,448),(850,492),'white')
arrow((947,263),(947,197),'white')
tag((947,286),'N')
route([(87,1020),(235,1020)],'white',6)
tag((161,991),'20 m')
for i,(y,title,body,col) in enumerate([
(152,'A    Northeast   /   adopted','42.446 m   •   v7 to v6 as seen from outside\nThree broad spans face the curved walk.\nP03 connects the book to the seated figure.\nP01 puts the doors behind the left span.\nThe arrow ends at the trial bank, 9.70 m\nfrom v7 and 7.10 m behind the roof line.',teal),
(426,'B    Northwest   /   rejected','49.719 m   •   v6 to v5 from Dining\nTest at 38% of the longer side per D02.\nThis puts the doors on the lawn, within\nthe reading-room glazing in the night views.\nThe crosswalk reaches the corner. It does\nnot lead to a second signed arcade.',brick),
(706,'What the plan establishes','D02 has no north arrow. Removing the\ncovered bay from the long dimension leaves\na near-square enclosed footprint. Do not\nscale the diagram into the GIS footprint.\n\nWhite    Rutgers ring, all eight edges\nYellow   GLB deck, original segmentation\nArrows  inward sightlines to candidate banks',ink)]):
    txt(1060,y,title,28,col,True)
    txt(1060,y+48,body,22)
txt(42,1090,'NJOGIS 2025 H8D8_SE   /   Rutgers GIS Services   /   Local review only. Landmark labels indicate approximate areas.',20)
im.save(ROOT/'previews/Orientation.png')
# Intersect each exported triangle with a vertical plane. Internal seams are retained.
fit=Site(site(FIT))
base=Site(site(MASTER))
im=Image.new('RGB',(1700,1210),paper)
d=ImageDraw.Draw(im)
txt(52,27,'Carr Library    /    opposite-side cuts',38,ink,True)
txt(54,85,'SW   →   NE       •       True scale       •       NAVD88 metres       •       Existing Round 5 surface missing at both approaches',22)
profiles=[]
for j,u in enumerate([W-door,21.2]):
    y=147+j*491
    def pos(v,z):return int(258+v*23),int(y+390-(z-30)*23)
    txt(50,y-31,('01    Door axis   /   U 32.745 m' if j==0 else '02    Central roof   /   U 21.200 m'),26,ink,True)
    for h in [31,33,35,40,45,50]:
        if h==50 and j==0:continue
        _,b=pos(0,h)
        d.line([(80,b),(1635,b)],'#dcded8',1)
        txt(56,b,str(h),17,ink,False,'mm')
    for n,m,t in mesh:
        t=t[(t[:,:,0].min(1)<u)&(t[:,:,0].max(1)>=u)]
        for f in t:
            pair=[]
            for a,b in zip(f,np.roll(f,1,0)):
                if (a[0]<u)!=(b[0]<u):
                    _,x,z=a+(b-a)*((u-a[0])/(b[0]-a[0]))
                    pair.append(pos(x,z))
            if len(pair)==2:d.line(pair,plum if 'F006' in n else ink,3)
    for xx in [np.linspace(-7,1,81),np.linspace(L-step,L+8,152)]:
        line=[]
        for x in xx:
            a,_=base.hit([u,x])
            b,_=fit.hit([u,x])
            profiles.append([j+1,u,x,*grid([u,x]),a,b])
            if b:line.append(pos(x,b))
        if line:d.line(line,teal,4)
    for U1,V1,h,c,_ in cloud:
        if c==2 and abs(U1-u)<.76 and -7<V1<L+8 and (V1<1 or V1>L-step):
            x,b=pos(V1,h)
            d.ellipse((x-2,b-2,x+2,b+2),fill='#da8238')
    low=fit.hit([u,.51])[0]
    txt(330,y+138,'R01    H45.577',21,ink,True)
    txt(325,y+246,'SW exposed to seat datum',21,brick,True)
    txt(325,y+278,f'{seat-low:.2f} m    /    fit H{low:.3f}',21)
    txt(946,y+210,'Arcade    H35.650',22,plum,True)
    txt(946,y+245,('Sill    H35.666' if j==0 else 'Glass line provisional'),20)
    txt(1442,y+180,'NE lip above fit',18,teal,True)
    txt(1442,y+209,f'{1000*(seat-fit.hit([u,L-.18])[0]):.0f} mm',21,teal,True)
    txt(92,y+400,'SW   /   spur',18,ink,True)
    txt(1442,y+400,'NE   /   mall',18,ink,True)
    if j:txt(953,y-63,'R04    H49.835',21,ink,True)
table('sections.csv','cut U V E N master_H fit_H',profiles)
txt(54,1095,'Dark   exported shell      •      Plum   NE arcade      •      Teal   expanded fit triangles      •      Orange   ground returns within 0.76 m of cut',21)
txt(54,1145,'Interiors omitted. The lower wall closure is provisional. Only the first cut crosses a proposed threshold. Neither section establishes accessible grade.',20)
im.save(ROOT/'previews/Sections.png')
