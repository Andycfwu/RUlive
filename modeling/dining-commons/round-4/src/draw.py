"""Export-derived plan and an explicitly diagrammatic section. Lengths and levels are metres."""
from intersect import *
from controls import *
import sys
sys.path.insert(0,'bridge')
from build import p,limits
dark='#153443';red='#ae382d';teal='#1d756e';gold='#bf782c';muted='#49606b';gray='#d3d9d6';light='#f6f5f0'
def begin(w,h):
 global im,d
 im=Image.new('RGB',(w,h),light);d=ImageDraw.Draw(im)
def txt(x,y,s,size=21,c=dark,anchor='la',bold=False):
 font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial'+(' Bold' if bold else '')+'.ttf',size)
 d.text((x,y),s,c,font=font,anchor=anchor)
def line(a,b,c=dark,w=2):d.line([a,b],c,w)
def ticks(a,b,c=muted):
 line(a,b,c)
 for x,y in [a,b]:line((x,y-8),(x,y+8),c)
H,hn=whole('model.glb')
B,bn=whole('bridge/model.glb')
g,gn=load();hit=Hits(g,gn)
begin(1730,1270)
fr=lambda xy:tuple(np.array([390,215])+(np.array(xy)-[155240,187620])*[8.5,-8.5])
def path(xy):return [fr(p) for p in xy]
def poly(t,c):d.polygon(path(en(t)),fill=c)
# Actual coverage from master triangles, excluding vertical faces.
for a,name in zip(g,gn):
 if a[:,2].max()<31:continue
 poly(a[:,:2],'#c1d9c4' if 'Lawn' in name else '#d9c4b4' if ('apron' in name or ('plaza' in name or 'Piazza' in name)) else '#e0e6df')
d.rectangle((885,0,1730,1270),light)
d.rectangle((0,0,885,117),light)
txt(52,28,'4176     /     Livingston Dining Commons',39,bold=True)
txt(53,86,'Round 4    •    EPSG 6526    /    NAVD88 metres    •    Grid north up    •    Local review',23,muted)
for tri in [H,B]:
 for i in np.argsort(tri[:,:,2].mean(1)):
  a=tri[i];v=np.cross(a[1]-a[0],a[2]-a[0])
  if v[2]<.0001:continue
  z=a[:,2].mean()
  c='#9c4939' if tri is B else ('#b39977' if z<41 else '#97a9ae' if z<45.8 else '#4a8980' if z<51 else '#1a5267')
  poly(a[:,:2],c)
d.line(path(verts),dark,2)
for i in [0,10,15,21,29,42,47,53]:
 x,y=fr(verts[i]);d.circle((x,y),5,red)
 txt(x+(-9 if i in [21,29,42,53] else 10),y+(-11 if i!=0 else 15),'v'+str(i),18,dark,'rm' if i in [21,29,42,53] else 'lm',True)
for index,(key,f) in enumerate(doors.items()):
 x,y=fr(en(f.point()));d.circle((x,y),14,red)
 txt(x,y+1,'ABCD'[index],17,'white','mm',True)
 line(fr(en(f.point(0,f.landing))),fr(en(f.point())),red,3)
 txt(x,y+1,'ABCD'[index],17,'white','mm',True)
for row in read('approaches.csv'):
 if float(row['distance'])!=3.5:continue
 d.circle(fr([float(row['E']),float(row['N'])]),2.7,teal if row['actual_H'] else gold)
line((83,242),(83,163),dark,4);d.polygon([(83,148),(76,170),(90,170)],dark);txt(83,138,'N',18,anchor='mm',bold=True)
ticks((77,1172),(247,1172));txt(165,1141,'20 m',19,anchor='ma')
txt(52,1218,'Rutgers GIS Services   /   NJOGIS   /   USGS   /   RuLive • expanded fit',18,muted)
txt(936,141,'Exported geometry and site coverage',32,bold=True)
txt(937,204,'The dark line is the indexed Rutgers ring. Colored roofs',22)
txt(937,236,'and overhangs come from the two exported meshes.',22)
for j,(c,s) in enumerate([('#b39977','Lower roof and canopies'),('#97a9ae','High flat roof and screens'),('#4a8980','Inclined surfaces'),('#1a5267','Club lantern'),('#9c4939','Removable bridge'),('#c1d9c4','Master lawn'),('#d9c4b4','Master plaza and apron'),(gold,'No site hit at 3.5 m'),(teal,'Site hit at 3.5 m')]):
 y=303+j*42;d.rectangle((939,y,969,y+21),c);txt(989,y-1,s,22)
txt(936,735,'Bank axes   /   C & D estimates',30,bold=True)
for i,(key,f) in enumerate(doors.items()):
 x,y=en(f.point());t=794+i*80
 txt(939,t,'ABCD'[i]+'    '+key+'     /     H %.3f'%f.h,24,red,bold=True)
 txt(988,t+37,'E %.3f       N %.3f'%(x,y),21)
txt(939,1125,'Unfilled space beyond the site edge has no master terrain.',21,muted)
txt(939,1160,'No landings, paving or landscape in either export.',21,muted)
im.save('previews/plan.png')
begin(1640,1050)
txt(55,36,'4176   /   4160      •      Bridge study',38,bold=True)
txt(57,97,'Longitudinal projection    /    southwest to the right    /    station zero at Student Center    /    metres',22,muted)
X=lambda s:round(194+48*s)
Y=lambda h:round(765-48*(h-34))
for z in np.arange(35,45.1,1):
 line((115,Y(z)),(1540,Y(z)),gray,1);txt(97,Y(z),str(int(z)),18,muted,'rm')
txt(80,181,'H',23,bold=True)
for a,b,title in [(-1.64,0,'4160'),(-end,-end+2.5,'4176')]:
 d.rectangle((X(a),Y(44.34),X(b),Y(35.18)),'#ddcfb8')
 txt((X(a)+X(b))/2,Y(42),title,21,dark,'mm',True)
d.rectangle((X(0),Y(p['roof_H']),X(-end),Y(p['soffit_H'])),'#c7d0cc',dark,width=2)
d.rectangle((X(0),Y(p['top_band_base_H']),X(-end),Y(p['glass_base_H'])),'#395868')
for y in np.linspace(p['glass_base_H'],p['top_band_base_H'],6):line((X(0),Y(y)),(X(-end),Y(y)),light,3)
for x in np.linspace(0,-end,1+p['bay_count']):line((X(x),Y(p['top_band_base_H'])),(X(x),Y(p['glass_base_H'])),'#c0c9c2',1)
for st in p['post_stations']:
 z=hit([p['post_offset'],-st])[0]
 d.rectangle((X(st)-13,Y(p['soffit_H']),X(st)+13,Y(z)),'#c6ae90',dark)
 d.rectangle((X(st)-16,Y(36.04),X(st)+16,Y(z)),'#96897e')
 txt(X(st),746,'%.2f'%st,19,muted,'mm')
for x1,x2,z in [(4,10,44.205),(10,16,44.230),(16,22,44.184)]:
 line((X(x1),Y(z)),(X(x2)-4,Y(z)),teal,7)
 txt(X((x1+x2)/2),Y(z)-26,'H %.3f'%z,20,teal,'mm',True)
for h,color in [(p['deck_H'],red),(p['soffit_H'],dark),(p['beam_H'],gold)]:
 line((X(.46),Y(h)),(X(-end-.14),Y(h)),color,3)
line((X(-.03),Y(39.36)),(X(.265),Y(39.36)),red,4)
grade=[(X(x),Y(hit([0,-x])[0])) for x in np.arange(.30,-end,.125)]
d.line(grade,muted,4)
txt(X(11.7),Y(37.5),'Open walking route',26,dark,'mm',True)
ticks((X(9),Y(35.85)),(X(18.5),Y(35.85)))
txt(X(13.75),Y(36.3),'9.50 m tested strip',20,anchor='mm')
for s in [0,-end]:
 txt(X(s),746,'%.2f'%s,19,muted,'mm')
ticks((X(0),793),(X(-end),793))
txt(X(-end/2),789,'  24.39 m   /   inferred hall limit  ',21,dark,'ms',True)
for x,c,t in [(83,teal,'Survey roof bands'),(452,red,'Trial deck 40.105'),(816,dark,'Soffit 39.455'),(1160,gold,'Edge beam 39.206')]:
 line((x,868),(x+38,868),c,5);txt(x+52,867,t,21,c,'lm',True)
txt(84,918,'Ground line sampled from expanded fit. Posts projected from either side. Both host walls remain closed.',22)
txt(84,959,'Deck, underside, supports and joints are adjustable. See clearance.csv for the tested strip only.',22)
im.save('bridge/section.png')
begin(1600,980)
txt(58,34,'Crossing    /    Trial support positions',38,bold=True)
txt(59,91,'View down    •    Student Center at left    •    +U southeast up    •    Southwest station to the right',22,muted)
def within(t,a,b):return ((t.min(1)<b)&(t.max(1)>a)).all(1)
def mapxy(pt):
 x,y=pt
 return (round(329-40*y),round(488-40*x))
for a,name in zip(g,gn):
 if (a[:,0].min()<-10 or a[:,0].max()>10 or a[:,1].max()>7 or a[:,1].min()<-30) and not box(-7,-29,7,6).intersects(Polygon(a[:,:2])):continue
 if a[:,2].max()<31:continue
 tile=Polygon(a[:,:2]).intersection(box(-7,-29,7,6))
 if tile.is_empty or tile.area<.00001:continue
 d.polygon([mapxy(q) for q in tile.exterior.coords], '#b8d3bd' if 'Lawn' in name else '#dea587' if 'apron' in name else '#e5d6c5' if ('plaza' in name or 'Piazza' in name) else '#dee3e4')
def paint(points,c):d.polygon([mapxy(q) for q in points],fill=c)
paint([(-7,-9),(7,-9),(7,-18.5),(-7,-18.5)],'#aed6d0')
for a in [H,whole('../../student-center/round-6/model.glb')[0]]:
 mask=within(a,[-7,-29,34.75],[7,6,38.99])
 for tri in a[mask]:
  q1=Polygon(tri[:,:2])
  if q1.area<.00001:continue
  shape=q1.intersection(box(-7,-29,7,6))
  if shape.area>.00001:paint(shape.exterior.coords,'#84796c')
for st in p['post_stations']:
 for x in [-p['post_offset'],p['post_offset']]:
  a,b=mapxy([x,-st]);d.rectangle((a-12,b-12,a+12,b+12),red)
for u,v in zip(limits(),[*limits()[1:],limits()[0]]):line(mapxy(u),mapxy(v),dark,3)
for key in ['crossing_west','crossing_east']:
 loc=[row for row in read('../../student-center/round-6/stations.csv') if row['name']==key and float(row['outward_m'])==0]
 loc=[mapxy((np.array([float(row['E']),float(row['N'])])-O)@R.T) for row in loc]
 line(loc[0],loc[-1],teal,9)
 x,y=loc[1];line((x,y),(x+356,y),teal,3)
 txt(x+26,y-27,key.split('_')[1].title()+' pair',19,teal,bold=True)
txt(115,162,'4160    /    closed upper wall',21,bold=True)
txt(1390,162,'4176    /    hall',21,anchor='ra',bold=True)
txt(881,254,'Tested route',24,teal,'mm',True)
txt(881,697,'9.50 m wide',24,teal,'mm',True)
for s in [0,*p['post_stations'],-end]:
 x,y=mapxy([0,-s]);txt(x,788,'%.2f'%s,19,anchor='ma')
ticks((329,826),(1305,826))
for x,c,t in [(93,red,'Trial feet'),(362,'#dea587','Existing apron'),(710,teal,'Door approach axes'),(1140,dark,'Bridge outline')]:
 line((x,898),(x+43,898),c,7);txt(x+59,898,t,21,c,'lm',True)
im.save('bridge/plan.png')
