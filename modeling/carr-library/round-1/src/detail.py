"""Architectural detail. P01 and P02 control NE, N29 and N34 control NW."""
from form import *
from letters import label

def glass(w,x,X,h,H,d,shade=0,pane='Vision'):
    # One outer optical plane with a recessed opaque stop, no duplicate reverse glass.
    reveal(w,'Joint',x,X,h,H,d,d-.38)
    # Tonal separation inside the reveal, no rooms or mirrored glass skins.
    z=h+.18*(H-h)
    flat(w,'Liner',x,X,h,z,d-.38)
    flat(w,'Tint',x,X,z,H,d-.38)
    if shade:
        b=H-(H-h)*shade
        flat(w,'Shade',x+.025,X-.025,b,H,d-.235)
        for z in np.arange(b+.045,H-.01,.081):
            flat(w,'Grout',x+.025,X-.025,z,z+.009,d-.229)
        bar(w,'Iron',x+.02,X-.02,b,b+.03,d-.2,d-.25)
    flat(w,pane,x,X,h,H,d)

def window(w,l,r,z,Z,d,n,trans=None,blinds=()):
    # Bronze caps stand proud of the rubber stop. Frame corners meet edge to edge.
    pitch=(r-l)/n
    for j in range(n+1):
        a,b=max(l,l+j*pitch-.037),min(r,l+j*pitch+.037)
        bar(w,'Frame',a,b,z,Z,d+.09,d-.07)
        bar(w,'Iron',a+.008,b-.008,z+.004,Z-.004,d+.101,d+.09)
    for j in range(n):
        a=l+j*pitch+.037
        b=l+(j+1)*pitch-.037
        rails=[(z,z+.09),(Z-.075,Z)]
        if trans: rails.insert(1,(trans-.043,trans+.043))
        for h,k in rails:
            bar(w,'Frame',a,b,h,k,d+.082,d-.062)
        for (_,h),(k,_) in zip(rails,rails[1:]):
            reveal(w,'Frit',a,b,h,k,d+.024,d,.016)
            shade=blinds[j] if blinds and k==Z-.075 else 0
            glass(w,a+.016,b-.016,h+.016,k-.016,d,shade)
    bar(w,'Cap',l-.01,r+.01,z-.045,z,d+.16,d-.15)

def leaves():
    group('F006_Threshold')
    bar(ne,'Cap',left-.10,right+.10,seat,seat+.016,sill+.189,sill-.31)
    group('F006_Bank')
    z=seat+.016
    h=z+2.24
    for p in [left-.044,right+.044]:
        bar(ne,'Frame',p-.044,p+.044,z,soffit,sill+.14,sill-.11)
    bar(ne,'Iron',left,right,h,h+.15,sill+.132,sill-.10)
    window(ne,left,right,h+.195,soffit,sill,2)
    for j in range(4):
        a=left+j*leaf
        b=a+leaf
        d=sill+.046
        for x in (a,b-.075):
            bar(ne,'Frame',x,x+.075,z,h,d,d-.077)
        l,r=a+.075,b-.075
        for p,q in [(z,z+.255),(z+1,z+1.11),(h-.097,h)]:
            bar(ne,'Frame',l,r,p,q,d,d-.07)
        for p,q in [(z+.255,z+1),(z+1.11,h-.097)]:
            reveal(ne,'Joint',l,r,p,q,d,d-.037,.019)
            glass(ne,l+.019,r-.019,p+.019,q-.019,d-.037,0,'DoorPane')
        x=b-.118 if j%2==0 else a+.118
        for y in [z+.891,z+1.185]:
            bar(ne,'Iron',x-.021,x+.021,y-.022,y+.022,d+.087,d-.045)
        bar(ne,'Pull',x-.016,x+.016,z+.86,z+1.22,d+.118,d+.087)
        bar(ne,'Iron',l+.075,r-.075,z+1.031,z+1.076,d+.032,d)
def arcade():
    landing()
    group('F006_Soffit')
    # Recesses are real pockets between ribs. Build the ribs without a second flat skin.
    box3('Lintel',.04,L-step,soffit+.22,W-.04,L-.445,soffit+.32)
    for i in range(6):
        x=.04+i*(W-.08)/6
        X=.04+(i+1)*(W-.08)/6
        for a,b in [(x,x+.52),(X-.52,X)]:
            box3('Panel',a,L-step,soffit,b,L-.445,soffit+.22)
        a=x+.52
        b=X-.52
        for c,C in [(L-step,L-step+.44),(L-1.34,L-.445)]:
            box3('Panel',a,c,soffit,b,C,soffit+.22)
        s,t=L-step+.44,L-1.34
        for j in range(1,4):
            u=s+(t-s)*j/4
            box3('Stone',a,u-.068,soffit+.039,b,u+.068,soffit+.22)
        for j in range(4):
            c=s+(t-s)*j/4+(.068 if j else 0)
            C=s+(t-s)*(j+1)/4-(.068 if j<3 else 0)
            for k in range(1,4):
                u=a+(b-a)*k/4
                box3('Stone',u-.068,c,soffit+.039,u+.068,C,soffit+.22)
    group('F006_Returns')
    for a,b in [(.08,1.01),(W-1.01,W-.08)]:
        bar(ne,'Brick',a,b,35.09,soffit,sill+.03,sill-.52)
    group('F006_Fixed')
    window(ne,1.01,left-.088,seat+.045,soffit,sill,4,seat+.83,(.83,.83,.80,.78))
    window(ne,right+.088,2*span-.03,seat+.045,soffit,sill,10,seat+.83)
    group('F006_FarInfill_Estimate')
    window(ne,2*span-.03,W-1.01,seat+.045,soffit,sill,8,seat+.83)
    leaves()

def pier(w,x,d,base,back):
    for a,b in [(-.63,-.078),(.078,.63)]:
        bar(w,'Brick',x+a,x+b,base,cap-.09,d,back)
    bar(w,'Brick',x-.078,x+.078,base+.01,cap-.10,d-.43,back-.015)

def upper(w,a,b,d,n,deep=False):
    z=ledge if not deep else ledge-.96
    arc=w==ne or (w==nw and a<step) or (w==se and a>step*6)
    bottom=soffit+.32 if arc else soffit
    bar(w,'Brick',a,b,bottom,z-.068,d,d-.79)
    if arc:
        if w==ne:
            bar(w,'Brick',a,b,soffit+.008,bottom,d,-.445)
        else:
            bar(w,'Brick',a,b,soffit+.009,bottom+.018,d,d-.29)
    bar(w,'Joint',a,b,soffit-.034,soffit,d+.013,d-.16)
    bar(w,'Stone',a,b,z-.068,z,d+.066,d-.79)
    # Tall section at the central interruption has a dropped breast.
    window(w,a,b,z+.045,cap-.09,d-.59,n)


def front():
    arcade()
    for i in range(4):
        group('F006_Piers')
        pier(ne,i*span,.48,35.0,-1.28)
        if i==0 or i==3:
            # Back the otherwise open corner joint at the two intersecting slot runs.
            a,b=(.40,1.39) if i==0 else (W-1.63,W-.40)
            bar(ne,'Brick',a,b,soffit+.34,cap-.094,-.84,-1.325)
        if i==3:break
        a=i*span+.63
        b=(i+1)*span-.63
        group('F006_Spandrels')
        upper(ne,a,b,-.43,8)
        u=(a+b)/2
        flat(ne,'Grout',u-.008,u+.008,soffit,ledge-.068,-.426)
    group('F006_Name')
    label(ne,'James Dickson Carr',5.82,41.96,6.42,.451,'White',-.363,-.433)
    label(ne,'Library',3.79,41.22,2.36,.545,'White',-.363,-.433)

def flank(w,tag,d):
    # From v6 towards v5 on Dining, from v3 towards v7 on Tillett.
    for j in range(1,7):
        u=j*step
        group(tag+'_Piers')
        pier(w,u,d+.79,32.92 if j in [1,6] else 33.86,d-1.38)
    for j in range(7):
        a=j*step+.63
        b=(j+1)*step-.63
        if w==nw and j==0:a=1.28
        if w==se and j==6:b=L-1.28
        group(tag+'_Breast')
        if j==3 and w==se:
            group('SE_MiddleUpper_Unresolved')
            bar(w,'Brick',a,b,soffit,cap-.09,d-.18,d-.85)
        else:
            upper(w,a,b,d,4,j==3 and w==nw)
        if j==(0 if w==nw else 6):continue
        group(tag+'_Base')
        bar(w,'Brick',a,b,30.48,seat,d-.13,d-.95)
        if w==nw and j!=3:
            group(tag+'_Reading')
            window(w,a,b,seat+.045,soffit,d-.26,4,seat+.824,
                   {1:(0,0,0,0),2:(.9,.92,.9,.88),4:(.75,.75,.76,.77),5:(0,0,.4,.5),6:(.8,.8,.8,.8)}[j])
            bar(w,'Stone',a,b,seat-.024,seat+.004,d+.06,d-.43)
        else:
            group(tag+('_Middle' if j==3 else '_Lower')+'_Unresolved')
            bar(w,'Brick',a,b,seat,soffit,d-.31,d-.87)
def low():
    # No claim of blank masonry or a verified opening on the low wall.
    group('SW_Base_Unresolved')
    for a,b in [(.63,1.92),(1.92,W-13.9),(W-13.9,W-4.4),(W-4.4,W-.63)]:
        bar(sw,'Brick',a,b,30.31,seat,-.51,-.95)
    group('SW_Closure_Unresolved')
    bar(sw,'Brick',.63,W-.63,seat,cap-.09,-.36,-.91)
    bar(sw,'Cap',.63,W-.63,seat-.082,seat,-.31,-.51)
    for u in [0,W]:
        group('SW_Corners')
        pier(sw,u,.44,31.63,-1.15)
        a,b=(.35,1.58) if u==0 else (W-1.12,W-.35)
        bar(sw,'Brick',a,b,31.65,cap-.094,-.64,-1.19)

if __name__=='__main__':
    rim()
    low()
    front()
    flank(nw,'F005',-.46)
    flank(se,'SE',.12)
    write('model.glb')
