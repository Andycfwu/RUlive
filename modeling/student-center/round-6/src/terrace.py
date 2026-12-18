"""Terrace option, independent of RUL_LSC. All dimensions in metres."""
from elevations import *
import mesh,json
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
mesh.prefix='STUDY_4160_Patio'
colors.update(Paver='877f78',JointPave='575553',Table='ddd4bf',Chair='9b2235')
s=patio.slab
lo,hi=34.825,35.260
left,right=4.91,12.81
rear,front=-.59,4.24
flight=1.48;start=.91;tread=.315
end=start+2*tread
cap=35.48;mid=35.99
plan=[]
im=Image.new('RGB',(1450,1190),'#faf8f1')
draw=ImageDraw.Draw(im)
def text(x,y,t,n=20):
 draw.text((x,y),t,font=ImageFont.truetype('/System/Library/Fonts/Avenir.ttc',n),fill='#1c3543')
text(54,20,'4160     /     RUTGERS ZONE                                      EXTERIOR STUDY     •     PROVISIONAL',27)
text(54,72,'Facing glazed wall   /   x right, d outward   /   metres NAVD88   /   see patio.csv for NJ coordinates and existing heights')
def point(name,i,x,d,h,conf='estimate'):
 uv0=patio.a+patio.u*x+patio.v*d
 plan.append([name,i,*uv0,*(uv0@R+O),h,conf])
def rect(name,a,b,c,d,h,color):
 for i,(x,y) in enumerate([(a,c),(b,c),(b,d),(a,d)]):point(name,i,x,y,h)
 draw.rectangle((100+107*(a-left),227+107*c,100+107*(b-left),227+107*d),fill=color,outline='#52656d',width=2)
rect('cut',left,right,rear,front,lo-.15,'#ccbba4')
s('Base',left,right,lo-.15,lo-.018,rear,front)
s('Base',left+.24,right-.24,lo-.018,hi,rear,start)
rect('landing',left+.24,right-.24,rear,start,hi,'#e3e0d7')
for x in [6.36,11.32]:
 rect('sill reference '+str(x),x-.47,x+.47,-.68,-.59,hi,'#a43146')
for name,a,b,c,d,h in [('west',left,left+.24,rear,front,cap),('east',right-.24,right,rear,front,cap),('front',left+.24,right-.24,front-.24,front,cap),('divider',left+flight,right-flight,start,end,mid)]:
 s('Split',a,b,lo-.018,h-.073,c,d)
 s('Base',a-.012,b+.012,h-.073,h,c-.012,d+.012)
 rect('cap '+name,a,b,c,d,h,'#bba488')
for name,a,b in [('A',left+.24,left+flight),('B',right-flight,right-.24)]:
 for i in range(3):
  h=hi-i*(hi-lo)/3;d=start+i*tread
  if i:
   s('Base',a,b,lo-.018,h,d,d+tread)
   rect(name+str(i),a,b,d,d+tread,h,'#c1c5c3')
  s('Hem',a+.01,b-.01,h,h+.003,d+tread-.07 if i else d-.07,d+tread-.014 if i else d-.014)
  point('flight '+name,i,a+.62,d,h)
 point('flight '+name,3,a+.62,end,lo)
rect('court',left+.24,right-.24,end,front-.24,lo,'#abb9bd')
for a,b in zip(np.linspace(left+.24,right-.24,13),np.linspace(left+.24,right-.24,13)[1:]):
 for d in np.linspace(end,front-.24,5)[:-1]:s('Paver',a+.003,b-.003,lo-.018,lo,d,d+(front-.24-end)/4-.006)
def furniture(x,d,h,w,seat):
 m='Chair' if seat else 'Table';z=h+(.45 if seat else .76);r=.19 if seat else .28
 s(m,x-w,x+w,z-.05,z,d-r,d+r)
 for i in (-1,1):
  for j in (-1,1):
   a=x+i*(w-.06);b=d+j*(r-.04)
   s('Dark',a-.021,a+.021,h,z-.05,b-.021,b+.021)
 if seat:s('Chair',x-w,x+w,z,z+.34,d+r-.05,d+r)
 rect(m+str(len(plan)),x-w,x+w,d-r,d+r,z,'#b8484a' if seat else '#faf7ee')
for x in (7.96,9.76):
 furniture(x,-.13,hi,.47,False);furniture(x,.46,hi,.24,True)
for x in (7.01,8.86,10.71):
 furniture(x,2.72,lo,.71,False)
 for y in [1.99,3.45]:
  for a in [-.38,.38]:furniture(x+a,y,lo,.24,True)
for i,(x,d) in enumerate([(4.42,.4),(4.42,4.68),(8.86,4.68),(13.29,4.68),(13.29,.4)]):
 point('retain lawn',i,x,d,None,'match master')
for j,(name,h) in enumerate([('A + B    /    two treads, three rises',hi),('C    /    through seat divider',mid)]):
 x0=55+j*705;text(x0,770,name,23)
 def xy(x,y):return x0+110*(x+.65),1060-(y-lo)*111
 line=[(rear,hi),(start,hi)]
 if j:line.extend([(start,mid),(end,mid)])
 else:
  for i in (1,2):line.extend([(start+(i-1)*tread,hi-i*.145),(start+i*tread,hi-i*.145)])
 line.extend([(end,lo),(4.,lo),(4.,cap),(front,cap)])
 draw.line([xy(*p) for p in line],fill='#993541',width=5)
 text(x0,1100,'35.260 landing     /     34.825 paving     /     35.480 rim')
text(1002,180,'A     left stair\nB     right stair\nC     centre wall\n\nUpper café tables\n+0.435 above court\n\nLower café tables\nDark paver modules\n\nCap at divider 35.990\nCut base 34.675\nLawn tie outside rim\n\nScale bar    1 m',22)
draw.line((1003,694,1110,694),fill='#223a4b',width=6)
im.save('site-study/plan-sections.png')
Path('.work/plan.json').write_text(json.dumps(plan))
mesh.save({k:v for k,v in maps().items() if k in ('Base','Split')},'site-study/patio.glb')
