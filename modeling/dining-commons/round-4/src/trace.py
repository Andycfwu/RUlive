"""Plan review of the entrance and the separate rows. Dimensions are in the control frame."""
from controls import *
from terrain import *
from PIL import Image,ImageDraw,ImageFont
im=Image.new('RGB',(1600,1120),'#faf9f5')
d=ImageDraw.Draw(im);ink='#173343';accent='#b53627';sea='#15746a';lite='#526372'
def label(x,y,msg,size=21,c=ink,b=False):
 f=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial'+(' Bold' if b else '')+'.ttf',size)
 d.text((x,y),msg,font=f,fill=c)
def path(points,c,w=3):d.line([px(x,y) for x,y in points],c,w)
def circ(x,y,r,c):
 u,v=px(x,y);d.ellipse((u-r,v-r,u+r,v+r),c)
def area(points,c,outline=None):d.polygon([px(x,y) for x,y in points],c,outline,width=3)
def px(u,v):return (618-30*u,1000-30*(v+35.8))
# Looking SW. +U is viewer left and +V points up.
label(48,38,'4176   /   Dining court and crossing',40,ink,True)
label(51,98,'Master site proposals     •     Local plan, NE up     •     Metres     •     Fields in master-site.csv',22,lite)
g,gn=load()
win=box(-21.3,-35.8,18.8,-8.2)
for t,name in zip(g,gn):
 if max(t[:,2])<33:continue
 a=Polygon(t[:,:2])&win
 if a.area>1e-7:area(a.exterior.coords,'#dce6d6' if 'Lawn' in name else '#ead5c4' if 'Piazza' in name or 'plaza' in name else '#e3e5e4')
for a in sh.get_parts((body-porch)&win):
 if a.area>1e-7:area(a.exterior.coords,'#c7c7bc',ink)
for a in sh.get_parts(porch&win):area(a.exterior.coords,'#d8d4c9',ink)
path([(-2.435,-24.39),(-2.29,-8.2)],ink);path([(2.435,-24.39),(2.29,-8.2)],ink)
rows=read('master-site.csv')
for key in dict.fromkeys(r['feature'] for r in rows):
 if key.startswith(("Club","4160","Avenue","SE arcade")):continue
 q0=[r for r in rows if r['feature']==key];pts=[(float(r['U']),float(r['V'])) for r in q0]
 if q0[0]['type']=='points':
  for a,b in pts:
   if key=='racks':path([(a-.75,b),(a+.75,b)],'#35628b',11)
   else:circ(a,b,9,'#956d3e')
 elif q0[0]['type']=='line':path(pts,sea if key!='cross walk' else accent,8)
 else:path([*pts,pts[0]],accent,4)
for r in read('bridge/posts.csv'):
 if float(r['s'])>9:
  x=float(r['U']);y=-float(r['s'])
  area(list(box(x-.302,y-.302,x+.302,y+.302).exterior.coords),ink)
f=Run(q[48],q[47])
for a in np.linspace(.26,f.w-.33,4):
 x,y=f.pt(a,-.27,0)[:2];area(box(x-.295,y-.295,x+.295,y+.295).exterior.coords,'#995c38')
label(97,519,'Racks on concrete shoulders',20,'#35628b',True)
label(247,771,'Brick',20,accent,True)
label(245,976,'Dining',19,ink,True)
label(555,377,'Bridge study',19,ink,True)
label(845,493,'Planting outside the pier line',20,sea,True)
label(927,655,'Independent hall arcade',20,ink,True)
for i,(color,word) in enumerate([(accent,'Brick edge or axis'),(sea,'Shrub line'),('#35628b','Rack center'),('#956d3e','Planter'),(ink,'Bridge foot'),('#995c38','Arcade foot')]):
 y=277+57*i;d.rectangle((1296,y,1315,y+19),color);label(1328,y-3,word,20)
label(1296,180,'Field check',26,ink,True)
label(1296,221,'All locations provisional',18,lite)
for i,s in enumerate(['Tinted areas show','expanded trial ground.','A lawn strip remains','beside the left edge.','Keep both accessible','approaches clear.']):label(1296,693+30*i,s,20,lite)
d.line((1310,948,1460,948),ink,4);label(1359,959,'5 m',19)
label(51,1051,'Site scope only. Verify all paving limits, fixture offsets, post stations and planting before integration. No site objects in the GLBs.',22,lite)
im.save('previews/site.png')
