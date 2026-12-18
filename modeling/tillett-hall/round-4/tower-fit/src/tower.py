"""North-east tower end. Dimensions in metres in the existing wall frame."""
from mesh import colors

colors.update(Aluminum='abaea9',Spandrel='ada797',RecessPane='3e4d59',
              Linen='e3dfd8',LinenDark='babcb2',SkyPane='586875',Joint='504d48',
              OchreBrick='754e3d')
def bay(w,x,r,bay_index):
    # Broad divided window plus a recessed vertical light on its left.
    # Course heights follow the adjoining field-identified five tiers.
    pitch=2.728
    L=x+.019;R=r-.019
    for m,a,b,d in [('Precast',L,L+.168,.086),('Panel',L+.168,L+.220,.012),
                    ('Precast',R-.160,R,.092),('Precast',R-.728,R-.538,.083)]:
        w.bar(m,a,b,39.91,54.364,-.455,d)
    w.pane('Joint',x,x+.019,39.91,54.364,-.062)
    w.pane('Joint',r-.019,r,39.91,54.364,-.062)
    w.bar('Panel',L+.22,R-.728,39.91,40.32,-.414,.004)
    w.bar('Panel',R-.538,R-.16,39.91,40.32,-.414,.003)
    for tier in range(5):
        z=40.32+tier*pitch
        S=z+.49;H=z+2.10
        a,b=L+.22,R-.728
        # Two horizontal shadow joints, sloped sill edge and deep concrete head.
        for m,lo,hi,depth in [('Precast',z,z+.065,.001),('Reveal',z+.065,z+.083,-.023),
                               ('Panel',z+.083,S-.116,-.012),('Precast',S-.116,S,.042),
                               ('Precast',H,z+pitch-.125,-.006),('Joint',z+pitch-.125,z+pitch-.106,-.049),
                               ('Panel',z+pitch-.106,z+pitch,-.012)]:
            w.bar(m,a,b,lo,hi,-.454,depth)
        mid=(a+b)/2
        w.bar('Joint',mid-.276,mid+.276,H-.026,H+.001,-.303,-.116)
        for t in (-.24,-.145,-.05,.045,.14,.235):
            w.bar('Frame',mid+t,mid+t+.013,H-.029,H-.024,-.288,-.127)
        # Reveal lining, aluminum perimeter, frame returns and central mullion.
        w.pane('RecessPane',a,b,S,H,-.519)
        w.bar('Aluminum',a,b,S,S+.055,-.475,-.321)
        w.bar('Aluminum',a,b,H-.051,H,-.473,-.350)
        for k in (a,mid-.027,b-.054):
            w.bar('Aluminum',k,k+.054,S+.055,H-.051,-.491,-.342)
        for j,(l,q) in enumerate([(a+.054,mid-.027),(mid+.027,b-.054)]):
            for t in (l,q-.014):w.bar('Seal',t,t+.014,S+.055,H-.051,-.416,-.365)
            l+=.014;q-=.014
            w.pane('SkyPane' if (tier+bay_index+j)%3 else 'RecessPane',l,q,S+.055,H-.051,-.502)
            w.pane('Glazing',l,q,S+.055,H-.051,-.384)
            # Some closed vertical blinds, some roller shades, some open.
            code=((0,3,0,1,3),(3,0,1,2,0),(1,2,3,2,1),(2,1,0,3,1),(0,1,2,2,3))[tier][bay_index]
            if code in (1,2):
                lo=S+.071 if code==1 else S+.23+(bay_index%2)*.19
                for i in range(15):
                    u=l+i*(q-l)/15
                    w.pane('LinenDark' if i%4==0 else 'Linen',u,u+(q-l)/15-.006,lo,H-.06,-.457)
                    w.pane('LinenDark',u,u+.016,lo,H-.06,-.448)
            elif code==3 or (tier+bay_index+j)%4==1:
                lo=S+(.085 if code==3 and not j else .83+.29*j)
                w.pane('LinenDark' if j else 'Linen',l,q,lo,H-.06,-.455)
                w.bar('Aluminum',l,q,lo,lo+.016,-.469,-.44)
        c,d=R-.538,R-.16
        w.bar('Panel',c,d,z,S+.106,-.441,-.068)
        w.bar('Panel',c,d,H-.077,z+pitch,-.441,-.068)
        w.pane('RecessPane',c,d,S+.106,H-.077,-.441)
        w.pane('LinenDark' if (tier+bay_index)%3 else 'SkyPane',c+.045,d-.045,S+.135,H-.096,-.415)
        w.pane('Glazing',c+.036,d-.036,S+.13,H-.09,-.352)
        for t in [c,c+.339]:w.bar('Aluminum',t,t+.039,S+.106,H-.077,-.44,-.31)
        w.bar('Precast',c,d,S+.045,S+.106,-.29,.018)
    w.bar('Precast',L+.220,R-.728,53.96,54.364,-.416,.002)
    w.bar('Panel',R-.538,R-.16,53.96,54.364,-.416,-.068)
