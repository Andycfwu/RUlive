"""C garden only. V decreases from left to right in Design Collective G2."""
import numpy as np

def tall(w):
    # Map G2 light centers into the retained passage span. One edge of the
    # mapped footprint splits the southernmost glass from its neighbor.
    for index,(v,width) in enumerate(zip(
        [36.51,35.65,34.84,33.92,32.86,31.95,31.13,30.245],
        [.81,.40,.40,.65,.65,.40,.40,.78])):
        u=(v-w.p[1])/w.t[1]
        if not 0<u<w.L:continue
        a,c=u-width/2,u+width/2
        b,h=41.985,47.045
        w.cut(a,c,b,h)
        w.flat("Gasket",a,c,b,h,-.118)
        w.flat("Glass" if index in (0,3,4,7) else "Pale",a+.067,c-.067,b+.064,h-.063,-.112)
        for x in [a,c-.054]:
            w.bar("Enamel",x,x+.054,b,h,.007,-.121)
            w.bar("Satin",x+.012,x+.042,b+.012,h-.012,.014,.006)
        for z in [b,h-.054,44.81]:
            w.bar("Satin",a+.054,c-.054,z,z+.054,.009,-.121)
        if index in (0,3,4,7):
            for z in (b,44.81):
                w.flat("Gasket",a+.058,c-.058,z+.048,z+.427,-.105)
                w.flat("Pale",a+.082,c-.082,z+.079,z+.38,-.097)
                w.bar("Enamel",a+.054,c-.054,z+.384,z+.44,.018,-.111)
                w.bar("Silver",a+.056,c-.056,z+.06,z+.09,-.045,-.099)
        w.bar("Satin",a-.02,c+.02,b-.024,b+.027,.081,-.126)

def west_rows(w):
    # Long and short units counted independently in G2. Keep the original
    # stepped plan; distribute marks to its nearest uninterrupted wall.
    top=[(52.12,1.92),(49.35,1.12),(46.55,1.12),(42.14,1.92),(39.95,1.08),
         (28.08,1.12),(25.45,1.12),(23,1.91),(19.73,1.12),(17.51,1.12),(13.61,1.92),
         (10.57,1.11),(8.36,1.11),(4.28,1.9),(1.02,1.12),(-3.71,1.12)]
    lower=[(52.67,1.92),(48.74,1.12),(46.04,1.12),(42.63,1.92),(40.19,1.12),
           (27.98,1.12),(25.17,1.12),(22.64,1.92),(20.19,1.12),(16.97,1.12),(14.48,1.92),
           (10.62,1.12),(7.9,1.12),(5.11,1.92),(1.78,1.12),(-1.76,1.92)]
    for z,marks in [(42.02,lower),(45.26,top)]:
        for v,width in marks:
            u=(v-w.p[1])/w.t[1]
            if 0<u<w.L:
                w.window(u,width,z,1.71)

def return_glass(w,start,end,sill,head,lights):
    # Continuous transom at the turn. Recess the glass inside the corner cap.
    w.screen(start,end,sill,head,lights,d=-.105)
    for x in np.linspace(start+.04,end-.04,lights+1):
        w.bar("Satin",x-.021,x+.021,sill+.08,head-.08,.028,.016)
    w.bar("Satin",start,end,sill+2.344,sill+2.383,.054,.042)

def entrance_cap(w,x,sill):
    # G2's wider pale surround and higher horizontal header. No change to shoes.
    for a in [x-1.102,x+1.045]:
        w.bar("Enamel",a,a+.057,sill+.105,sill+2.56,.153,-.11,True)
    w.bar("Satin",x-1.102,x+1.102,sill+2.35,sill+2.555,.155,-.12,True)
    w.bar("Enamel",x-1.115,x+1.115,sill+2.522,sill+2.579,.192,-.119,True)

def pier_maps():
    from PIL import Image
    from pathlib import Path
    out=Path('src/textures')
    rng=np.random.default_rng(4179)
    y,x=np.indices((512,512))
    u=(x+64*((y//64)%2))%512
    dist=np.minimum(abs((u+64)%128-64),abs((y+32)%64-32))
    tone=(rng.normal(0,2.5,(8,4))[y//64,u//128]+rng.normal(0,2,x.shape)
          -np.where(dist<1,28,np.where(dist<2,7,0)))
    base=np.clip(tone[:,:,None]+[194,181,160],0,255).astype('uint8')
    Image.fromarray(base).save(out/'C_Pier_base.jpg',quality=94)
    dy,dx=np.gradient(np.clip(dist,0,2)*.26)
    normal=np.stack([-dx,dy,np.ones_like(dx)],axis=-1)
    normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
    Image.fromarray((127.5*(normal+1)).round().astype('uint8')).save(out/'C_Pier_normal.png')
    Image.fromarray(np.stack([np.ones_like(x)*255,np.where(dist<2,235,211),x*0],axis=-1).astype('uint8')).save(out/'C_Pier_mr.png')
