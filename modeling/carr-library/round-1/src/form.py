"""Carr layout. x along each elevation increases to the viewer's right."""
from mesh import *
def axis(a,b): return Axis(np.array(a,float),np.array(b,float))
ne=axis([W,L],[0,L])
nw=axis([0,L],[0,0])
se=axis([W,0],[W,L])
sw=axis([0,0],[W,0])
step=L/7
span=W/3
seat=35.65
soffit=40.15
ledge=42.89
cap=44.22
door=9.70
leaf=.96
left,right=door-2*leaf,door+2*leaf
sill=-step
def rim():
    group('R01_Deck')
    # Keep every recorded segment even where the mapped vertices almost line up.
    for a,b in zip(v[:-1],v[1:]):
        face('Roof',(*b,H),(*a,H),(W/2,L/2,H))
    # Extended membrane out to actual fascia, behind the raised edges.
    outer=box(-.41,-.60,W+.65,L+.09)
    top('Roof',outer-plan,H)
    for tag,m,x,X,y,Y,Z in [
        ('R02','NW',-.41,.38,-.60,L-.78,46.296),
        ('R02','SW',.38,W+.65,-.60,.24,46.296),
        ('R02','SE',W-.11,W+.65,.24,L-step*1.5,46.296),
        ('R03','SE',W-.11,W+.65,L-step*1.5,L-.78,46.260),
        ('R03','NE',-.41,W+.65,L-.78,L+.09,46.260)]:
        group(tag+'_Rim_'+m)
        box3('Panel',x,y,H,X,Y,Z-.075)
        box3('Stone',x,y,Z-.075,X,Y,Z)
    group('Fascia')
    # Four continuous runs stop at the corner of the adjacent run.
    for w,a,b,d in [(ne,-.65,W+.41,.09),(nw,-.09,L+.60,.41),
                      (sw,-.41,W+.65,.60),(se,-.60,L+.09,.65)]:
        flat(w,'Panel',a,b,cap,H,d)
        # Give the fascia a return to the outer roof line.
        face('Panel',w.pt(b,cap,d-.25),w.pt(a,cap,d-.25),w.pt(a,H,d-.25),w.pt(b,H,d-.25))
    box3('Stone',-.41,-.60,cap-.09,W+.65,L+.09,cap)
    # Preserve the lower shelf visible between the elevated central mass and
    # the thin eastern rim. Plan extents inferred from clustered cell centers.
    group('R06_Shelf')
    box3('Cap',24.12,21.42,H,25.91,27.60,46.265)
    group('R05_Curb')
    for x,y,X,Y in [(16.23,20.68,24.12,28.46),(24.12,20.68,26.41,21.42),
                   (24.12,27.60,26.41,28.46),(25.91,21.42,26.41,27.60)]:
        box3('Cap',x,y,H,X,Y,46.76)
        box3('Stone',x,y,46.76,X,Y,46.862)
    group('R04_Envelope')
    box3('Cap',18.62,21.60,46.862,24.04,27.33,49.70)
    # Two round dark areas in O, no mechanical specification or inferred internals.
    lid=box(18.58,21.56,24.08,27.37)
    for a,b in zip(lid.exterior.coords,list(lid.exterior.coords)[1:]):
        face('Stone',(*a,49.70),(*b,49.70),(*b,49.835),(*a,49.835))
    for u in [20.10,22.56]:
        disc=sh.Point(u,24.46).buffer(1.09,quad_segs=12)
        lid=lid-disc
        top('Cap',disc-disc.buffer(-.074),49.835)
        top('Frit',disc.buffer(-.074),49.835)
    top('Stone',lid,49.835)
def landing():
    group('F006_ArcadeSeat')
    bar(ne,'Stone',.47,W-.47,35.10,seat-.055,-.18,sill)
    # Individual pavers confined to the covered building seat, joints below toe level.
    group('F006_Flags')
    cols,rows=51,9
    for i in range(cols):
        for j in range(rows):
            a=.47+(W-.94)*i/cols
            b=.47+(W-.94)*(i+1)/cols
            c=sill+(-.18-sill)*j/rows
            e=c+(-.18-sill)/rows
            bar(ne,('Flag','Flag','FlagWarm','FlagCool')[(7*i+3*j+i*j)%4],a+.004,b-.004,seat-.055,seat,e-.004,c+.004)
    top('Grout',box(.47,L+sill,W-.47,L-.18),seat-.007)
def blockout():
    rim()
    group('Enclosure')
    box3('Brick',.4,.3,30.5,W-.1,L-step,soffit)
    box3('Brick',.4,.3,soffit,W-.1,L-.42,ledge)
    box3('Frit',.78,.69,ledge,W-.58,L-1,cap-.09)
    for i in range(4):
        x=i*span
        bar(ne,'Brick',x-.48,x+.48,35.08,cap-.09,.36,-1)
    landing()
if __name__=='__main__':
    materials()
    blockout()
    write('previews/Block.glb')
