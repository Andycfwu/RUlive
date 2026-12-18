"""Owner field photographs 1013–1020. All positions in street UVH metres."""
from geo import *
from export import palette
palette['Scarlet']=('a61e35',.46,.01)

def mark(w,x,z,d,size=.32):
    # Simple block lettering, in local wall coordinates.
    def pt(i,j):return (x+size*(i/8-.5),z+size*(j/8-.5),d)
    for a,b,c,e in [(0,0,4,1),(1,1,3,7),(0,7,6,8),(3,3.4,6,4.5),(5,0,8,1)]:
        w.face('Scarlet',pt(a,b),pt(c,b),pt(c,e),pt(a,e))
    w.face('Scarlet',pt(5.4,3.4),pt(7,4.5),pt(7,7),pt(5.4,8))
    w.face('Scarlet',pt(5,1),pt(7,1),pt(5.5,3.4),pt(3.5,3.4))

def jamb(w,h):
    b=37.37 if w.p[0]<155 else 37.415
    mid=np.linspace(.35+.04,w.L-.35-.04,11)[5]
    w.screen(mid-1.36,mid+1.36,b,h-.06,2,door=1)
    # Punched pairs, masonry between. Preserve the existing pair and base exactly.
    for start in [.56,3.7, w.L-5.44,w.L-2.30]:
        band(w,start,start+1.74,b+.18,h-.16,2,d=-.13)
        w.bar('Gasket',start+.085,start+1.655,b+.27,b+.58,-.083,-.136)
        for z in np.arange(b+.29,b+.57,.054):
            w.bar('Silver',start+.09,start+1.65,z,z+.014,-.058,-.091)

def band(w,l,r,base,head,n,rows=1,d=.049):
    w.cut(l,r,base,head)
    w.flat('Glass',l,r,base,head,d-.012)
    for x in np.linspace(l+.024,r-.024,n+1):
        edge=x<l+.03 or x>r-.03
        w.bar('Enamel' if edge else 'Silver',x-.024,x+.024,base,head,max(.012,d+.085) if edge else d+.074,min(-.012,d-.025) if edge else d-.018)
        w.bar('Satin',x-.014,x+.014,base+.01,head-.01,d+.079,d+.070)
    grid=np.linspace(base,head,rows+1)
    for j,(z,t) in enumerate(zip(grid,grid[1:])):
        for i,(x,X) in enumerate(zip(np.linspace(l,r,n+1)[:-1],np.linspace(l,r,n+1)[1:])):
            w.flat(('Pale','Glass','Glass','Spandrel')[(j+2*i)%4],x+.038,X-.038,z+.07,t-.07,d)
            if t-z>2.7:w.bar('Silver',x,X,t-.71,t-.66,d+.05,d-.013)
        w.bar('Silver',l,r,z,z+.065,d+.082,d-.02)
    w.bar('Silver',l,r,head-.07,head,d+.081,d-.025)
    if d>0:
        for z in [base+.002,head-.060]:
            w.bar('Silver',l+.048,r-.048,z,z+.058,d-.016,-.009,True)
    if d<0:
        for z in [base,head-.061]:w.bar('Silver',l+.05,r-.05,z,z+.061,.008,d+.069)

def shade(w,l,r,z,reach=.52):
    # Shallow folded frame and four independent fins.
    for x in np.linspace(l+.055,r-.055,5):
        w.bar('Silver',x-.026,x+.026,z-.125,z+.028,reach,.012,True)
    for dep in np.linspace(.13,reach,4):
        w.bar('Satin',l,r,z,z+.042,dep+.022,dep-.033,True)

def entrance(w,x,h,court):
    width=3.76 if court else 3.45
    a,b=x-width/2,x+width/2
    w.cut(a,b,h-.1,h+2.99)
    w.flat('Reveal',a,b,h-.10,h+2.99,-.17)
    w.bar('Satin',x-1.045,x+1.045,h-(.031 if court else .022),h+.001,.092,.001 if court else -.08,True)
    if court:
        for dx in [-.49,.49]:mark(w,x+dx,h+1.56,-.046,.405)
    for i in (a,x-.98,x,x+.98,b):
        w.bar('Enamel',i-.04,i+.04,h,h+2.95,.075,-.18)
    for z in [h,h+2.28,h+2.89]:
        w.bar('Satin',a,b,z,z+.065,.072,-.18)
    for l,r in [(a,x-.98),(x-.98,x),(x,x+.98),(x+.98,b)]:
        w.flat('Glass',l+.046,r-.046,h+.068,h+2.28,-.052)
        w.flat('Pale',l+.046,r-.046,h+2.346,h+2.89,-.06)
        if x-1<l<x+.95:
            w.bar('Enamel',l+.038,r-.038,h+.066,h+.23,.046,-.084)
            w.bar('Enamel',l+.04,r-.04,h+.89,h+.96,.045,-.072)
            pos=x-.106 if l<x else x+.106
            w.bar('Satin',pos-.017,pos+.017,h+.78,h+1.28,.155,.037,True)
    for l,r in [(a-.7,a-.045),(b+.045,b+.7)]:
        w.bar('Warm' if court else 'Enamel',l,r,h-.06,h+3.16,.061,-.014)
    w.bar('Cap',a-.81,b+.81,h+3.05,h+3.19,1.49,-.01,True)
    w.bar('Enamel',a-.86,b+.86,h+3.15,h+3.41,1.57,-.02,True)
    for i in np.linspace(a,b,3):
        w.bar('Silver',i-.085,i+.085,h+2.93,h+3.05,1.46,.022,True)
    for i in [x-1.06,x+1.06]:
        w.bar('Light',i-.074,i+.074,h+3.02,h+3.052,1.04,.9,True)

def setup(w,k):
    x,y=w.p+.5*w.t*w.L
    key=None
    if k==2 and y>54 and w.L>65:key='Parking'
    if k==2 and x<112 and w.n[0]<-.99:key='Corner'
    if k==2 and 39<y<40 and w.L>42 and w.n[1]<-.9:key='Courtyard'
    if k==2 and 167<x<168 and w.n[0]<-.99 and w.L>25:key='Bike'
    w.field=key

def omit(w,l,r,z):
    if not getattr(w,'field',None):return False
    x,y=w.p+w.t*((l+r)*.5)
    half=(r-l)/2+.10
    if w.field=='Parking':
        return (abs(x-155.32)<(2.86 if z<41 else 2.48)+half and z<60) or (x-half<114.93 and z<57)
    if w.field=='Corner':return y+half>51.48 and z<57
    if w.field=='Courtyard':return abs(x-155.45)<2.62+half and z<48
    if w.field=='Bike':return 11-half<y<38+half and z<45
    return False

def apply(w):
    key=w.field
    if not key:return
    old=w.group
    w.group=key
    if key in ('Parking','Corner'):
        a=w.L-3.46 if key=='Parking' else 0
        b=a+3.46
        band(w,a,b,40.93,57.10,2,5,.254)
        w.bar('Silver',a,b,40.67,40.93,.392,-.02,True)
        for z in np.linspace(40.93,57.10,6)[1:]:
            w.bar('Cap',a,b,z-.055,z+.026,.52,.002,True)
        if key=='Parking':
            # The GIS turn is 90.4 degrees. Bridge the projected outside arris.
            w.bar('Silver',b-.012,b+.321,40.91,57.11,.323,-.011,True)
            w.bar('Satin',b+.27,b+.33,40.91,57.10,.333,.267,True)
            w.bar('Silver',b-.008,b+.392,40.677,40.934,.396,-.012,True)
            for z in np.linspace(40.93,57.10,6)[1:]:
                w.bar('Cap',b-.006,b+.518,z-.053,z+.027,.522,-.01,True)
        band(w,a+.14,b-.14,37.39,40.48,2)
    if key in ('Parking','Courtyard'):
        court=key=='Courtyard'
        x=((155.45 if court else 155.32)-w.p[0])/w.t[0]
        entrance(w,x,37.355 if court else 37.280,court)
        n=3 if court else 4
        span=1.86 if court else 2.34
        a=x-span;b=x+span
        high=47.96 if court else 60.74
        band(w,a,b,41.45,high,n,2 if court else 6)
        if court:mark(w,x,46.18,.054)
        for j in [a-.38,b]:w.bar('Warm',j,j+.38,40.64,high,.021,-.022)
        for z in np.arange(44.24,high-.1,6.44):shade(w,a,b,z)
    if key=='Bike':
        a,b=1.54,w.L-1.56
        band(w,a,b,37.24,44.31,17,2,-.22)
        for x in np.linspace(a,b,18)[1::2]:mark(w,x-(b-a)/34,39.06,-.212,.245)
        for x in np.linspace(a+.17,b-.17,5):
            # Round columns in front of the upper and lower glass, independent of racks.
            for t in np.arange(12):
                aa,bb=2*np.pi*np.array([t,t+1])/12
                loc=lambda q,z:(x+.19*np.cos(q),z,.04+.19*np.sin(q))
                w.face('Stone',loc(aa,37.03),loc(aa,44.32),loc(bb,44.32),loc(bb,37.03))
    w.group=old

def facade(w):
    # Street has three exposed rows above a deeper double-height opening.
    outer=w.n[1]<0
    bottom=44.81 if outer else 41.54
    w.cut(.002,w.L-.002,41.54,bottom) if outer else None
    band(w,.04,w.L-.04,bottom+.12,54.58,6,3 if outer else 4,-.285)
    w.bar('Silver',.04,w.L-.04,bottom+.009,bottom+.29,.04,-.34,True)
    for z in np.arange(bottom+.42,54.,3.23):
        shade(w,.04,w.L-.04,z,.59)
    if outer:
        for i,z in [(0,46.49),(4,46.49),(3,49.73),(5,49.73)]:
            mark(w,.04+(w.L-.08)*(i+.5)/6,z,-.276,.37)
        for t in (.12,w.L-.2):w.bar('Silver',t,t+.072,bottom+.18,54.65,.035,-.29)
        # Street plaque on the right stone jamb.
        w.bar('Reveal',w.L+.19,w.L+.83,38.78,39.31,.062,-.047,True)
        for i,rows in enumerate([['111','101','111','001','111'],['111','100','111','001','111']]):
            for j,row in enumerate(rows):
                for k,c in enumerate(row):
                    if c=='1':
                        x=w.L+.24+.114*i+.025*k
                        w.flat('Enamel',x,x+.025,39.12+.025*(4-j),39.145+.025*(4-j),.064)

def passage(Wall,plane,area):
    low=41.54;high=44.81;step=1.05
    plane('Passages','Reveal',area&box(150,-7,161,step),high,False)
    plane('Passages','Reveal',area&box(150,step,161,11),low,False)
    front=Wall((151.5,step),(160.05,step),'Crosspiece')
    band(front,.08,8.47,low+.71,high-.045,6,1,.025)
    for x in (2.175,4.975,7.775):mark(front,x,43.84,.033,.40)
    front.bar('Enamel',0,8.55,low+.008,low+.72,.165,-.12,True)
    for x in np.linspace(.68,7.87,6):front.flat('Silver',x,x+.017,low+.01,low+.7,.166)
    for x in [0,8.43]:front.bar('Silver',x,x+.12,low+.005,high,.17,-.22)
    for x,dx in [(151.5,1),(160.05,-1)]:
        w=Wall((x,-5.59 if dx==1 else step),(x,step if dx==1 else -5.59),'Crosspiece')
        w.flat('Warm',0,w.L,low,high,.001)
    for lo,hi,z in [(-5.53,step,high),(step+.015,9.75,low)]:
        w=Wall((151.51,lo),(160.04,lo),'Slats')
        for d in np.arange(.014,hi-lo-.082,.106):
            w.bar('Wood',0,w.L,z-.049,z+.002,-d,-d-.087)
        for d in np.linspace(1.46,hi-lo-1.36,2):
            for u in [1.42,4.27,7.11]:
                # Circular downlight trim and inset face.
                for j in range(12):
                    a,b=2*np.pi*np.array([j,j+1])/12
                    def pt(t,r,h):return w.pt(u+r*np.cos(t),z-h,-d-r*np.sin(t))
                    tri('Slats','Light',[pt(0,0,.069),pt(b,.086,.069),pt(a,.086,.069)])
                    tri('Slats','Silver',[pt(a,.086,.069),pt(b,.086,.069),pt(b,.093,.041),pt(a,.093,.041)])
    # Court-side open grille. Keep the continuous measured roof and both jamb contacts.
    g=Wall((151.5,9.78),(160.05,9.78),'Grille')
    for x in np.linspace(.04,8.51,6):g.bar('Silver',x-.04,x+.04,44.73,44.93,.03,-3.04,True)
    for d in np.linspace(.02,3,19):g.bar('Satin',0,8.55,44.92,45.01,-d,-d-.051,True)
    g.bar('Silver',0,8.55,44.69,45.02,-3.02,-3.13,True)
    for x in [0,8.36]:g.bar('Warm',x,x+.19,41.553,45.04,.05,-3.14,True)

from export import tri
