"""True longitudinal sections cut through the tested post lines and host GLBs."""
from intersect import *
from controls import *
import sys
sys.path.insert(0,'bridge')
from build import p
hall,_=whole('model.glb')
host,_=whole('../../student-center/round-6/model.glb')
link,_=whole('bridge/model.glb')
g,_=load()
sky='#f8f7f2';ink='#153443';red='#ab3e2d';teal='#13796c';gray='#ced7d6';earth='#927643'
img=Image.new('RGB',(1800,1350),sky);draw=ImageDraw.Draw(img)
def text(x,y,s,size=23,c=ink,bold=False,anchor='la'):
 f=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial'+(' Bold' if bold else '')+'.ttf',size)
 draw.text((x,y),s,font=f,fill=c,anchor=anchor)
text(70,42,'4160   /   4176      •      End sections through both post lines',39,bold=True)
text(72,111,'Southwest to the right     /     NAVD88 metres     /     Exported triangle cuts at U ±1.83     /     Vertical scale matches horizontal',23)
for j,(tag,left,t) in enumerate([('4160   /   Student Center',-2.,host),('4176   /   Dining',18.,hall)]):
 for i,u in enumerate([-p['post_offset'],p['post_offset']]):
  x0=103+(2*j+i)*432
  X=lambda s:round(x0+(s-left)*48)
  Y=lambda z:round(971-(z-35)*48)
  text(x0,196,tag,23,ink,True)
  text(x0,237,'U %+.2f    •    %s shaft'%(u,'NW' if i==0 else 'SE'),21,red)
  for h in range(35,46):
   draw.line((x0,Y(h),x0+384,Y(h)),gray,1)
   if not (j or i):text(x0-15,Y(h),str(h),18,ink,False,'rm')
  for st in range(int(left),int(left)+9,2):
   draw.line((X(st),Y(35),X(st),Y(35)+8),ink,1)
   text(X(st),Y(35)+14,str(st),18,ink,False,'ma')
  def section(mesh,color,width):
   tri=mesh[(mesh[:,:,0].max(1)>u)&(mesh[:,:,0].min(1)<=u)]
   clip=box(left,34.68,left+8,45.48)
   for q in tri:
    pts=[]
    for a,b in zip(q,np.roll(q,-1,0)):
     if (a[0]>u)==(b[0]>u):continue
     x,y,z=a+(b-a)*((u-a[0])/(b[0]-a[0]))
     pts.append((-y,z))
    seg=sh.LineString(pts).intersection(clip)
    if seg.is_empty or seg.geom_type!='LineString':continue
    draw.line([(X(x),Y(y)) for x,y in seg.coords],color,width)
  section(t,ink,3);section(g,earth,4);section(link,teal,3)
  st=p['post_stations'][j]
  text(X(st),Y(44.8),'s %.2f'%st,19,red,True,'ma')
  draw.line((X(st),Y(44.35),X(st),Y(44.53)),red,2)
  for h,name in [(44.206,'roof'),(39.455,'soffit')]:
   text(X(st+(-1.46 if j==0 else 1.82)),Y(h)-8,'%.3f'%h,18,teal,True,'md')
text(70,1049,'s in metres from the shared GIS midpoint',22)
for x,label,c in [(70,'Host envelope',ink),(474,'Removable study',teal),(932,'Existing master grade',earth),(1422,'Post stations',red)]:
 draw.line((x,1129,x+50,1129),c,5);text(x+68,1114,label,23,c,True)
text(70,1192,'Keep both upper ends closed. The 18 mm relief at each wall is narrower than a pixel here. See anchors.csv for design coordinates.',23)
text(70,1244,'The edge beams and transverse heads fall below the field soffit. Read the 3.945 m gap only within the central test strip.',23)
img.save('bridge/ends.png')
