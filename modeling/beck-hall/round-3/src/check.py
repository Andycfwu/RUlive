"""Draw two normal cuts plus the unrolled station profile. Heights are absolute."""

from contact import *
from PIL import Image, ImageDraw, ImageFont
import rasterio as rio
from rasterio.windows import from_bounds

out = ROOT / "previews"
paper = "#f7f5ed"
ink = "#1e3545"
muted = "#475e69"
red = "#9f4336"
teal = "#097879"
gold = "#b47825"


def start(w, h):
    global im, d
    im = Image.new("RGB", (w, h), paper)
    d = ImageDraw.Draw(im)


def txt(x, y, s, size=22, c=ink, b=False):
    f = ImageFont.truetype(
        "/System/Library/Fonts/Supplemental/Arial" + (" Bold" if b else "") + ".ttf",
        size,
    )
    d.text((x, y), s, c, font=f)


def dot(p, c, r=5):
    x, y = p
    d.ellipse((x - r, y - r, x + r, y + r), c)


site=Site(actual())
raw=list(read(ROOT/'model.glb',lambda n:True))
old=list(read(ROOT.parent/'round-2/model.glb',lambda n:True))
def parts(a,name):return np.concatenate([t for n,m,t in a if n=='RUL_BECK_'+name])
for name in ('R01','R02','R03','LawnSlots','F009Upper','F009Unresolved','R04Backing','R04Frame'):
 assert np.array_equal(parts(raw,name),parts(old,name)),name
assert not any('Trial' in n or 'LandingSE' in n for n,m,t in raw)
t=np.concatenate([t for n,m,t in raw])
for i in (12,20):print('anchor',i,grid(v[i]),np.linalg.norm(t[:,:,:2]-v[i],axis=-1).min())
horiz=t[(abs(t[:,:,2]-37.895)<.00004).all(1)]
horiz=horiz[np.cross(horiz[:,1]-horiz[:,0],horiz[:,2]-horiz[:,0])[:,2]>0]
p=sh.polygons(horiz[:,:,:2]);overlap=sh.area(p).sum()-sh.union_all(p).area
print('H37.895 upward duplicate area',overlap);assert overlap<1e-5
for n in ['ForkGrid','LandingNE','ForkSill','BusinessDoor']:
 a=parts(raw,n)[:,:,2];print(n,a.min(),a.max())
w=edge(0)
for l,r in [(1.35,8.82),(1.35,8.82)]:
 print('front gaps',[(37.895-(site.hit(w.pos(s,1.23))[0] or np.nan))*1000 for s in [l,r]])
 print('seat max and coverage',site.stats(Polygon([w.pos(x,y) for x,y in [(l,-.28),(r,-.28),(r,1.23),(l,1.23)]])))
a=t.reshape(-1,3);S,D=((a[:,:2]-w.p)@np.array([w.x,w.d]).T).T
# Exact triangle vs projected walk rectangle in the headroom range
def route(i,l,r,b,f,h,H):
 w=edge(i);poly=Polygon([w.pos(x,y)for x,y in [(l,b),(r,b),(r,f),(l,f)]])
 q=t[(t[:,:,2].min(1)<H)&(t[:,:,2].max(1)>h)]
 print('building route blockers',i,np.sum(sh.intersects(sh.polygons(q[:,:,:2]),poly)))
route(0,2.41,7.76,.05,2.5,37.92,40.03)
route(19,7.64,9.25,.02,1.9,34.12,36.16)
ties=[]
def tie(i,name,s,D,h):
 p=edge(i).pos(s,D);H,node=site.hit(p)
 ties.append([i,name,round(s,4),round(D,4),*grid(p).round(5),round(h,4) if h else '',node,round(H,4) if H else '',round(h-H,4) if h and H else ''])
for k,l,r in [('baseline',1.35,8.82),('seat',1.35,8.82)]:
 for s in (l,r):tie(0,k,s,1.23,37.895)
for s in [2.357,5.085,7.813]:tie(0,'sill',s,0,37.908)
for s in np.arange(0,8.51,.5):tie(0,'walk axial',5.085,s,37.895-max(s-1.23,0)*.014)
for s in np.arange(0,7.51,.5):tie(2,'slope from v2',edge(2).l-s,1,None)
for s in [7.53,8.445,9.36]:tie(19,'low seat',s,0,34.096)
for s in [7.62,9.25,10.77]:
 for D in [.15,2.36]:tie(19,'bottom',s,D,34.08)
steps=[(-2,.0),(-1.55,.12),(-1.22,.28),(-.93,.43),(-.60,.58),(-.29,.74),(.012,.89),(.31,1.04),(.62,1.17)]
for j,(x,y) in enumerate(steps):
 for D in [.23,1.27,2.29]:tie(19,'step '+str(j),12.623+x,D,34.141+(y if j else -.03))
for name,s,hh in [('out',9.623,[.003,.058,.132,.204,.286,.358,.425,.463,.476]),('back',11.163,[.958,.933,.851,.8,.681,.591,.514,.466,.49])]:
 for D,h in zip([3.755,4.905,5.905,6.905,7.905,8.905,9.905,10.905,11.655],hh):tie(19,name,s,D,34.141+h)
for s in (8.9,10.45,11.9):
 for D in [4.9,7.9,9.9]:tie(19,'rail axis only',s,D,None)
table('ties.csv','face control station_from_second_vertex outward E N H host host_H proposal_minus_host',ties)
print('low',ties[40:43]);print('missing',sum(not r[7] for r in ties))
start(1510,790)
txt(45,32,'4145     /     Business School approach      •      F019',32,b=True)
txt(45,86,'Outline from GIS    /    NW is down    /    teal = scan fit    /    gold = proposed site only    /    S from v20 in metres')
def xy(s,d):return 81+53*s,158+47*d
d.line([xy(0,-.5),xy(0,0),xy(edge(19).l,0),xy(edge(19).l,-.5)],ink,5)
for j in range(0,20,2):txt(*xy(j,-.67),str(j),17)
d.line([xy(7.53,0),xy(9.36,0)],teal,10)
for a,b,A,B in [(7.48,0,10.86,2.55),(10.86,0,13.1,2.55),(8.9,2.55,11.91,11.95)]:
 d.rectangle([xy(a,b),xy(A,B)],outline=gold,width=4)
for x,y in steps[1:]:d.line([xy(12.623+x-.15,0),xy(12.623+x-.15,2.55)],gold,2)
for r in ties:
 if r[0]==19:dot(xy(r[2],r[3]),teal,4)
for a,b,s in [(0,.3,'v20   /   F020 return'),(16,.3,'v19   /   F018'),(3.9,1.15,'Door   •   H34.096'),(13.5,1.1,'8 rises'),(12.6,6,'Ramp return'),(5.4,6,'Low run'),(12.6,11,'Turn   •   H34.61')]:txt(*xy(a,b),s,20)
txt(913,376,'Hold site cut',27,red,True);txt(913,422,'The current mesh buries this entrance.',21)
txt(913,460,'Do not cut the SE Dining notch.',21)
im.save(out/'Overlay.png')
start(1540,905)
txt(52,32,'4145     /     Vertical sections      •      H in NAVD88 metres',33,b=True)
txt(52,90,'Teal    measured walking surface      /      coral    current host      /      grey    modeled underside      /      vertical exaggerated')
for j,(name,h,span) in enumerate([('Fork  •  outward from F000',37.5,9),('Stair  •  SW from S10.62',33.9,3),('Switchback  •  NW from wall',33.9,12)]):
 y=358+249*j
 txt(50,y-168,name,21,b=True)
 def pt(s,H):return 445+985*s/span,y-(H-h)*50
 for k in range(5):
  H=int(h+.5)+k
  if H-h>4:break
  x,Y=pt(0,H);d.line([(x,Y),(1430,Y)],'#dddacf',1);txt(385,Y-10,str(H),18)
 for k in [0,span/2,span]:txt(*pt(k,h-.11),f'{k:g} m',16)
 for label in [['walk axial'],['step'],['out','back']][j]:
  q=[r for r in ties if r[1].startswith(label) and (j!=1 or r[3]==1.27)]
  for index,col in [(8,red),(6,teal)]:
   ps=[pt(r[2]-10.62 if j==1 else r[3],r[index]) for r in q if r[index]!='']
   if j==1 and index==6:ps=[ps[0]]+[a for p,b in zip(ps,ps[1:]) for a in [((p[0]+b[0])/2,p[1]),((p[0]+b[0])/2,b[1]),b]]
   d.line(ps,col,4)
 if not j:
  d.line([pt(0,40.484),pt(.08,40.484),pt(.08,40.855),pt(.689,40.855),pt(.689,40.484),pt(.846,40.484),pt(.846,40.855),pt(1.456,40.855),pt(1.456,40.484),pt(1.585,40.484)],ink,4)
  txt(52,y-112,'Seat and approach target',20)
im.save(out/'Sections.png')
assert np.array_equal(parts(raw,'LandingNE'),parts(old,'LandingNE'))
for D in (1.231,1.25,1.33):
 hits=[site.hit(w.pos(s,D))[0] for s in np.linspace(1.35,8.82,81)]
 print('front',D,'missing',hits.count(None),'range',np.nanpercentile(np.array(hits,float),[0,100]))
def overlay(footprints):
    start(1560, 910)
    txt(42, 28, "4145    /    Roof and footprint checks", 34, b=True)
    txt(
        44,
        85,
        "North up     •     EPSG:6526 metres     •     White   Rutgers GIS     /     Coral   exported roofs     /     D1 and D2   controls",
    )
    bounds = (155082, 187518, 155180, 187608)
    with rio.open(TOP / "phase-1a/cache/H8D8_SE.tif") as f:
        print("Full ortho",f.bounds, f.res, "nodata", f.nodata)
        assert f.crs.to_epsg() == 6527
        window = from_bounds(*(np.array(bounds) * 3937 / 1200), transform=f.transform)
        assert f.dataset_mask(window=window).min() > 0
        arr = f.read([1, 2, 3], window=window)
        assert np.all(arr.max(0) > 0)
        a = Image.fromarray(
            np.uint8(arr.transpose(1, 2, 0) * (215.0 / np.iinfo(arr.dtype).max))
        ).resize((735, 675))
    for j, x in enumerate([35, 793]):

        def pt(q):
            e, n = grid(q)
            return x + 7.5 * (e - bounds[0]), 148 + 7.5 * (bounds[3] - n)

        if j == 0:
            im.paste(a, (x, 148))
        else:
            d.rectangle((x, 148, x + 735, 823), ink)
            for r in cells:
                if r["class"] != "6":
                    continue
                a, b = pt(uv([float(r["E"]), float(r["N"])]))
                c = {
                    "R01": "#72c0ae",
                    "R02": "#77a1d2",
                    "R03": "#fbd386",
                    "R04": "#f5b3d8",
                    "R05": "#aa97d2",
                }.get(r["patch"], "#586975")
                d.rectangle((a - 1.8, b - 1.8, a + 1.8, b + 1.8), c)
        d.line([pt(q) for q in v], "white", 5)
        for f in footprints:
            d.line([pt(q) for q in f.exterior.coords], "#ec6444", 2)
        for i, label in [(12, "D1"), (20, "D2")]:
            q = pt(v[i])
            dot(q, "white", 6)
            txt(q[0] + 8, q[1] - 16, label, 19, "white", True)
        txt(x + 655, 167, "↑  N", 22, "white", True)
        d.line((x + 26, 785, x + 101, 785), "white", 4)
        txt(x + 28, 752, "10 m", 18, "white")
    txt(36, 841, "NJOGIS 2025    /    local review only", 20)
    txt(793, 841, "USGS 2023    /    green R01    blue R02  gold R03    pink R04    lilac R05", 17)
    im.save(out / "RoofOverlay.png")
roof_edges=[]
for name in ('R01','R02','R03'):
 a=parts(raw,name)
 poly=sh.union_all(sh.polygons(a[:,:,:2]))
 assert poly.hausdorff_distance(regions[name][0])<.0001
 roof_edges.extend(sh.get_parts(poly))
overlay(roof_edges)
