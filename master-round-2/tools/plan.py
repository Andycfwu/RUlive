"""Southern site zones. Image picks use the 3 px/m north-up working grid of the 2025 NJ ortho."""
from site_data import *
from shapely import set_precision, make_valid, union_all
import csv
def xy(i,j):
    return i/3-165,j/3+109
def trace(*coords):
    return Polygon([xy(*p) for p in coords])
def path(r,*coords):
    return LineString([xy(*p) for p in coords]).buffer(r)
def clean(g):
    return sh.set_precision(sh.make_valid(g),.005)
def u(*geoms):
    return sh.union_all([clean(g) for g in geoms])
# Continue the three road corridors at their actual northern cut widths.
rock=trace((107,120),(152.4,120),(112,178),(98,193),(0,327),(-10,327),(-10,278),(51,194),(61,171),(85,150))
joy=trace((1125.8,120),(1232.9,120),(1238,147),(1253,164),(1330,198),(1330,248),
          (1260,209),(1224,185),(1201,181),(1185,191),(1164,188),(1170,174),(1170,157),(1158,140))
service=trace((894.84,120),(932.1,120),(944,202),(952,222),(966,237),(1008,257),(1042,262),
   (1091,254),(1121,235),(1156,190),(1170,170),(1194,187),(1138,253),(1127,275),(1163,345),
   (1137,354),(1108,289),(1097,281),(1074,280),(972,301),(939,315),(918,333),(899,368),
   (889,401),(892,431),(905,455),(921,471),(953,468),(954,502),(906,502),(877,463),
   (866,430),(868,390),(876,351),(897,316),(925,298),(949,290),(972,275),(964,258),
   (944,242),(929,222),(912,151))
# Small island and western service access, using the road edge trace instead of buffering the plaza centerline.
island=trace((941,234),(960,252),(964,269),(954,277),(926,281),(935,257))
access=trace((914,207),(940,225),(928,258),(903,291),(858,392),(817,431),(788,413),(820,372),(862,317))
side=path(3.9,(1261,506),(1291,477),(1306,402),(1327,343))
road=(u(rock,joy,service,access,side).buffer(.7).buffer(-.7)-island.buffer(-.8).buffer(.8))&F
# Rutgers polygons include area under some roof overhangs. Only pave actual approaches here.
data=list(csv.DictReader(open('sources/landing.csv')))
base=next(r for r in data if r['line']=='row_0' and r['order']=='2')
ox,oz=float(base['E'])-155235,187849-float(base['N'])
dx,dz=(155352.744004-float(base['E']))/2.23,(float(base['N'])-187688.919316)/2.23
def street(x,d):
    return (ox+(x+1.35)*dx-d*dz,oz+(x+1.35)*dz+d*dx)
def apron(x,y,X,Y):
    return Polygon([street(a,b) for a,b in [(x,y),(X,y),(X,Y),(x,Y)]])
landing=apron(-8,-.48,1.8,10)
court=frame(box(57,19.5,64.4,26.4),True)
brick=u(landing,apron(-24,-.5,1.6,9.9),court,
        trace((640,441),(733,409),(779,350),(822,369),(838,428),(822,474),(812,511),(668,512)),
        trace((921,117),(935,212),(913,228),(868,193),(845,180),(886,110)),
        path(3.95,(822,424),(853,394),(884,337),(904,289)),
        path(4.4,(527,354),(721,491)),path(4.1,(634,442),(586,505)))
# Preserve GIS lawn cutouts. Trim road centrelines from service drives where mapped.
walk=u(walks,brick,path(3.05,(331,119),(561,284)),path(2.25,(528,349),(553,280),(678,116)))&F
# Small apron near the end of the wedge does not extend through the neighboring wall.
curb=road.buffer(.22)-road
brick=(brick&F)-road-curb
concrete=walk-brick-road-curb
lot=parking-road-curb-walk
lawn=F-road-curb-brick-concrete-lot
# The crosswalks and lane breaks are traced from NJ 2025. These marks are illustrative.
paint=[]
def stripes(a,b,w,count):
    v=np.subtract(b,a); l=np.linalg.norm(v); perp=v[::-1]*[1,-1]*w/l
    for f in (np.arange(count)+.5)/count:
        p=a+f*v;r=v/count*.26
        paint.append(trace(p+perp-r,p+perp+r,p-perp+r,p-perp-r))
stripes((76,134),(96,150),7,8)
stripes((59,140),(76,154),7,7)
stripes((1157,130),(1139,152),7,8)
stripes((1244,186),(1224,210),7,9)
paint+= [path(.07,(127,121),(-4,299)),path(.07,(1183,117),(1323,220))]
marks=u(*paint)&road
zones={'Asphalt':road-marks,'Stripe':marks,'CurbSouth':curb&F,'Piazza':brick,'WalkSouth':concrete,'ApronSouth':lot,'GrassSouth':lawn}
zones={k:clean(g&F) for k,g in zones.items()}
# Snap the traced inputs once, then partition the result at full precision.
# Rounding both sides of each derived boundary independently leaves tiny slivers.
available=F
for k in list(zones):
    g=available if k=='GrassSouth' else available & sh.set_precision(zones[k],0)
    g=sh.union_all([p for p in sh.get_parts(g) if p.geom_type=='Polygon'])
    zones[k]=g
    available=available-g
if __name__=='__main__':
    from PIL import Image,ImageDraw
    im=Image.new('RGB',(1320,372),'white')
    def draw(g,color):
        for p in sh.get_parts(g):
            if p.geom_type!='Polygon':continue
            mask=Image.new('1',im.size)
            dr=ImageDraw.Draw(mask)
            for i,r in enumerate([p.exterior,*p.interiors]):
                dr.polygon([((x+165)*3,(z-149)*3) for x,z in r.coords],fill=not i)
            im.paste(color,mask=mask)
    for (k,g),col in zip(zones.items(),['#696f75','white','#777777','#c49878','#e8e4db','#948d94','#a8be8f']):
        print(k,round(g.area,1))
        draw(g,col)
    for n,g in buildings.items():draw(g,'#373643' if n==4160 else '#b4afb0')
    draw(landing,'red');draw(court,'blue')
    print('total',sum(g.area for g in zones.values()),F.area,street(0,1))
    im.save('build/plan.png')
