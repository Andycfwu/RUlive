"""December field fit. U increases toward SE, V toward NE. Heights in NAVD88.
All door groups are closed. Shift the signed wall with back, never move the ring.
"""
from mesh import *
from revision import word
from details import stack
top=39.91
# 1029: free end, brick pier, walk and long wall to the right.
core=sh.Polygon([(4.55,-6.40),(9.28,-6.40),(9.28,-5.75),(9.71,-5.75),
                 (9.71,-3.05),(6.28,-3.05),(6.28,-2.72),(4.55,-2.72)])

def edge(T,name,a,b):return Face(T,name,a,b)

# Separate cuts keep the tower, glass walk, stair block and end arcade independent.
def carve(base,back):
    for box in [(-2,-12.4,17,-1.75),(23.98,-18.10,42.32,-14.95),
                (42.27,-16.95,63.85,-12),(back,-30.12,74.1,-20.0),
                (74.0,-34.4,89,-28.25),(85.75,-41.05,89,-34.39)]:
        base=base-sh.box(*box)
    return base.simplify(.0001)

def upper(T,i,start,end,count,kind):
    w=edge(T,'FieldUpper',*p[i:i+2])
    L=w.L
    for a,b in [(0,start),(end,L)]:
        if b-a>.001:w.pane('Unresolved',a,b,top,44.166,0)
    if kind=='brick':
        w.bar('Brick',start,end,top,44.166,-.20,.002)
        return
    for a,b in zip(np.linspace(start,end,count+1)[:-1],np.linspace(start,end,count+1)[1:]):
        for lo,hi in [(39.91,40.52),(40.54,41.03),(42.76,43.14),(43.16,44.166)]:
            w.bar('Precast',a,b,lo,hi,-.48,.01)
        for z in (40.52,43.14):w.pane('Reveal',a,b,z,z+.02,-.046)
        for x in np.linspace(a+.24,b-.34,5):
            for k in [0,.098]:w.pane('Reveal',x+k,x+k+.032,43.16,44.15,.013)
        for x in [a+.025,a+.28,b-.44,b-.185]:
            w.bar('Precast',x,x+.144,40.35,44.16,-.39,.114)
        if kind=='panel':
            w.bar('Panel',a,b,41.03,42.76,-.30,-.012)
        else:
            w.pane('Glass',a,b,41.03,42.76,-.39)
            for j,(left,right) in enumerate(zip(np.linspace(a+.42,b-.43,4)[:-1],np.linspace(a+.42,b-.43,4)[1:])):
                w.pane('Glazing',left,right,41.09,42.70,-.267)
                w.pane('Shade' if j!=1 else 'Blind',left,right,41.16+.3*j,42.70,-.33)
                w.bar('Coping',left,left+.042,41.08,42.71,-.32,-.20)
            for z in (41.03,42.70):w.bar('Coping',a+.41,b-.42,z,z+.06,-.38,-.196)
            w.bar('Rim',a+.41,b-.42,41.00,41.04,-.29,.033)
def post(T,x,y,foot,size=.45):
    r=size/2
    T.solid('WalkPosts','Precast',sh.box(x-r,y-r,x+r,y+r),foot,top)
def coffers(T,opening):
    # Coffer sides project below the existing structural soffit. Fit only in exposed regions.
    strips=[]
    for x0,y0,x1,y1 in [(0,-12.39,16.22,-.22),(24.1,-18.1,63.8,-13.94),(66,-30.1,73.9,-22.95),(74,-34.4,88,-29)]:
        for x in np.arange(x0+.16,x1-.05,1.24):strips.append(sh.box(x,y0,x+.10,y1))
        for y in np.arange(y0+.09,y1-.05,1.24):strips.append(sh.box(x0,y,x1,y+.10))
    geom=sh.union_all(strips).intersection(opening.buffer(-.013,join_style='mitre'))-core.buffer(.003,join_style='mitre')
    T.sides('Waffle','Soffit',geom,39.715,top)
    T.flat('Waffle','Precast',geom,39.715,False)
    for x,y in [(2.1,-7.9),(4.5,-4.3),(70.3,-26.9),(78.4,-31.1),(48.3,-14.9)]:
        T.solid('Waffle','Rim',sh.box(x-.24,y-.14,x+.24,y+.14),39.66,39.902)

def label(w,centre,h,size,d,txt='TILLETT HALL'):
    # Original block lettering, decreasing station reads left-to-right from outdoors.
    glyph={'T':['11111','00100','00100','00100','00100','00100','00100'],
           'I':['1']*7,'L':['1000']*6+['1111'],'E':['1111','1000','1000','1110','1000','1000','1111'],
           'A':['01110','10001','10001','11111','10001','10001','10001'],
           'H':['10001']*3+['11111']+['10001']*3,' ':['00']*7}
    glyph.update(V=['10001']*4+['01010']*2+['00100'],N=['10001','11001','11001','10101','10011','10011','10001'],U=['10001']*6+['01110'])
    x=centre+size*(sum(len(glyph[c][0])+1 for c in txt)-1)/2
    for c in txt:
        for j,row in enumerate(glyph[c]):
            for i,pix in enumerate(row):
                if pix=='1':w.pane('Rim',x-(i+1)*size,x-i*size,h+(6-j)*size,h+(7-j)*size,d)
        x-=size*(len(row)+1)

def doors(w,c,h,mode):
    metal=mode=='Metal'
    w.name=mode
    w.bar('Coping' if metal else 'Seal',c-.96,c+.96,h-.021,h+.014,.013,.205)
    for k in [-.95,-.036,.88]:w.bar('Frame' if metal else 'Seal',c+k,c+k+.07,h,h+2.27,.021,.163)
    for sign in (-1,1):
        mid=c+sign*.457
        if metal:
            w.bar('Frame',mid-.421,mid+.421,h+.016,h+2.2,.03,.105)
        else:
            for z,t in [(.02,.21),(.91,1.15),(2.09,2.23)]:
                w.bar('Seal',mid-.422,mid+.422,h+z,h+t,.05,.145)
            for z,t in [(.21,.91),(1.15,2.09)]:
                w.pane('Glass',mid-.425,mid+.425,h+z,h+t,.057)
                w.pane('Glazing',mid-.415,mid+.415,h+z,h+t,.112)
        x=c+sign*.081
        w.bar('Coping' if metal else 'Rim',x-.02,x+.02,h+.83,h+1.20,.104,.206)
        if metal:w.bar('Rim',x-.025,x+.025,h+.022,h+2.19,.102,.123)
    w.bar('Seal',c-.963,c+.963,h+2.22,h+2.31,.012,.17)
def entrance(T,name,u,y,h,double=False):
    width=4.54 if double else 3.16
    w=edge(T,name,[u,y],[u,y-width]) if double else edge(T,name,[u,y],[u+width,y])
    w.pane('Seal',0,width,h,top,.021)
    for x in [0,width-.058,2.08 if not double else 2.39]:
        w.bar('Seal',x,x+.058,h,39.72,.026,.179)
    for z in (h+.15,h+1.06,h+2.25,h+2.67,39.62):
        w.bar('Seal',0,width,z,z+.053,.033,.184)
    w.pane('Glazing',width-.32 if double else 2.16,width-.06,h+.18,h+2.21,.082)
    if not double:w.pane('Glazing',.06,.107,h+.18,h+2.21,.08)
    w.pane('Glass',.05,width-.06,h+2.72,39.6,.09)
    label(w,1.4 if double else 1.10,h+2.383,.024,.048)
    if not double:
        w.bar('Seal',-.72,-.13,h+1.12,h+1.88,.014,.081)
        word(w,-.222,h+1.57,.082,.017)
        label(w,-.407,h+1.437,.009,.090,'AVENUE E')
        label(w,-.422,h+1.241,.0083,.09)
        w.bar('Rim',-.72,-.13,h+1.787,h+1.81,.081,.087)
        # Head glazing, sidelight and two dark rails interrupt the sidelight.
        w.pane('Glass',2.15,width-.06,h+.18,h+2.21,.051)
        w.bar('Seal',2.14,width-.048,h+.94,h+1.142,.1,.149)
        w.pane('Glazing',.06,width-.06,h+2.72,39.60,.114)
        w.bar('Seal',2.10,2.16,h+2.72,39.62,.101,.153)
    for c in ([1.4,3.36] if double else [1.10]):doors(w,c,h,name)

def shop(w,length,h,n,bay=None):
    for j in range(n):
        x=j*length/n;t=(j+1)*length/n
        if j==bay:
            doors(w,(x+t)/2,h,'WalkDoor')
            w.name='WalkGlass'
            w.pane('Glass',x,t,h+2.30,39.75,.04)
        else:
            w.pane('Glass',x,t,h+.07,39.75,.026)
            w.pane('Glazing',x+.023,t-.023,h+.22,39.62,.082)
            if j%4!=1:w.pane('Blind',x,t,h+1.45+(j%3)*.37,39.62,.042)
        w.bar('Coping',x,x+.048,h,39.78,.035,.152)
        for z in [h+.065,h+.67,39.28,39.72]:
            if j!=bay or z>39:w.bar('Coping',x,t,z,z+.05,.038,.159)
    w.bar('Frame',length-.044,length,h,39.77,.036,.15)
def fronts(T,base,back):
    for i,a,b,count,kind in [(4,0,11.64,2,'glass'),(7,0,6.4,1,'glass'),
         (8,6.07,8.90,1,'brick'),(9,0,5.82,1,'panel'),(12,0,9.4,2,'glass'),
         (23,20.8,37.08,3,'glass')]:upper(T,i,a,b,count,kind)
    coffers(T,P-base)
    def brick(a,b):
        w=edge(T,'WalkBrick',a,b)
        w.pane('Brick',0,w.L,34.81,39.91,.009)
    # Carr approach along +U. Exterior of 53 faces +V. Keep daylight past last pier.
    e=edge(T,'WalkBrick',[1.18,-12.4],[14.72,-12.4])
    e.pane('OchreBrick',0,e.L,34.81,39.91,.009)
    entrance(T,'Plaque53',10.97,-12.4,36.43)
    for y in [-4.1,-7.15,-11.93]:
        post(T,14.58,y,36.21)
    # Add the two small light panels visible beneath the coffer grid.
    for x in (11.78,13.02):
        T.solid('Waffle','Rim',sh.box(x-.34,-11.92,x+.34,-11.48),39.876,39.905)
    for y in [-4.1,-7.15,-10.2,-13.26,-16.31,-19.42]:
        post(T,.23,y,36.21)
    w=edge(T,'WalkBrick',*p[25:27])
    w.pane('Brick',.1,8.98,34.82,39.90,-1.632)
    # Vertical strips in the brick return on the right of 1029/1030.
    for x in (2.64,5.63,8.59):
        w.bar('Seal',x,x+.47,36.4,39.84,-1.631,-1.60)
        w.pane('Blind',x+.041,x+.429,36.9,39.32,-1.591)
        for j in (x,x+.436):w.bar('Rim',j,j+.034,36.42,39.86,-1.61,-1.555)
    w=edge(T,'WalkGlass',*p[23:25])
    w2=edge(T,'WalkGlass',w.pt(20.9,-1.948),w.pt(35.9,-1.948))
    shop(w2,15,36.37,12)
    for x in [21.1,26.0,31,35.8]:
        pt=w.pt(x,-.57);post(T,*pt,35.59)
    # A toward B, then a separate lower run after the steps.
    brick([24.1,-18.1],[29.7,-18.1])
    shop(edge(T,'WalkGlass',[29.71,-18.1],[42.29,-18.1]),12.57,36.37,10)
    shop(edge(T,'WalkGlass',[43,-16.95],[60.6,-16.95]),17.6,35.99,11,3)
    brick([60.61,-16.95],[63.83,-16.95])
    for x in (25,30.4,35.9,41.5):post(T,x,-16.54,36.13)
    for x in (43.2,48.1,53.1,58.1,63.1):post(T,x,-14.75,35.80)
    # B-end junction. Brick tower return and metal pair stay distinct from transom.
    brick([back,-20.02],[back,-30.12])
    brick([back,-30.12],[73.9,-30.12])
    entrance(T,'Signed',back,-23.42,36.45,True)
    doors(edge(T,'Metal',[back,-20.02],[back,-22.9]),1.49,36.45,'Metal')
    post(T,73.11,-23.67,36.20)
    # C end. Independent line of sight along a covered aisle. Keep its far wall.
    brick([74,-30.14],[74,-34.39])
    w=edge(T,'WalkGlass',[74,-30.55],[74,-34.22])
    shop(w,3.66,36.44,4)
    brick([74.1,-34.4],[85.75,-34.4])
    shop(edge(T,'WalkGlass',[85.75,-34.45],[85.75,-40.9]),6.45,36.38,5)
    for y in [-29.57,-34.12,-39.3]:post(T,87.3,y,36.16)
    for x in (78.15,82.71):post(T,x,-29.57,36.16)
