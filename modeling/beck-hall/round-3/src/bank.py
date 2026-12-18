from mesh import *
def canopy(w):
    group("Fascia")
    # Local exposed coffer grid. All horizontal concrete stops clear of the cap.
    pitch=w.l/12
    bar(w,"Panel",0,w.l,40.855,41.105,1.585,0)
    bar(w,"Panel",0,w.l,40.493,40.855,1.585,1.48)
    bar(w,"Cap",0,w.l,41.105,41.143,1.60,-.01)
    flat(w,"Grout",0,w.l,40.785,40.799,1.588)
    for i in range(1,12):
        s=pitch*i
        flat(w,"Grout",s-.006,s+.006,40.5,41.102,1.589)
    group("ForkGrid")
    for i in range(13):
        s=i*pitch
        bar(w,"Stone",max(0,s-.075),min(s+.075,w.l),40.484,40.855,1.48,-.04)
    for i in range(12):
        a=i*pitch+.075;b=a+pitch-.15
        for D,B in [(.08,-.04),(.846,.689),(1.48,1.456)]:
            bar(w,"Stone",a,b,40.484,40.855,D,B)
        if i in (2,3,5,8,9):
            # Recessed circular bezel with solid diffuser, no scene lights.
            u=(a+b)/2
            for t in np.arange(16)*np.pi/8:
                def p(t,r,h):return w.pt(u+r*np.cos(t),h,1.15+r*np.sin(t))
                T=t+np.pi/8
                face("Cap",p(t,.102,40.853),p(T,.102,40.853),p(T,.083,40.824),p(t,.083,40.824))
                face("White",p(t,.083,40.824),p(T,.083,40.824),p(0,0,40.824))

def lower(w,h):
    # Operational subdivision unknown. One continuous recessed metal assembly.
    a,b,z,t=7.53,9.36,34.096,36.35
    group("F019Return")
    flat(w,"Brick",0,a,32.27,h)
    flat(w,"Brick",b,w.l,32.27,h)
    flat(w,"Brick",a,b,t,h)
    flat(w,"Skirt",a,b,32.27,z)
    reveal(w,"Brick",a,b,z,t,0,-.24,open_base=True)
    group("BusinessDoor")
    bar(w,"Stone",a,b,z-.068,z,-.008,-.32)
    bar(w,"Pull",a,b,z,z+.012,-.078,-.30)
    bar(w,"Cap",a,b,z+.012,t,-.277,-.33)
    for s in [a,b-.062]:
        bar(w,"Iron",s,s+.062,z+.012,t,-.219,-.306)
    bar(w,"Iron",a+.062,b-.062,t-.07,t,-.219,-.305)
    bar(w,"Pull",a+.062,b-.062,z+.98,z+1.049,-.227,-.28)
    bar(w,"Iron",a+.062,b-.062,z+.968,z+.98,-.24,-.28)
