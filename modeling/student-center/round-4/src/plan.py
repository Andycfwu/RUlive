"""A section of both exports only. No scan mesh, point traces or photos."""
from entries import *
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import struct,json
def section(path):
 b=Path(path).read_bytes()
 size=struct.unpack_from('<I',b,12)[0]
 j=json.loads(b[20:20+size])
 def attr(i):
  a=j['accessors'][i]
  return np.frombuffer(b,'<f4' if a['componentType']==5126 else '<u4',count=a['count']*(3 if a['type']=='VEC3' else 1),offset=size+28+j['bufferViews'][a['bufferView']]['byteOffset']).reshape(-1,3)
 for mesh in j['meshes']:
  p=mesh['primitives'][0]
  v=attr(p['attributes']['POSITION']).astype(float)
  t=np.c_[S.xd(v[:,[0,2]]*[1,-1]+[155235,187849]),v[:,1]+35-S.height][attr(p['indices'])]
  for h in [1.36,1.43,1.50]:
   a=t[(t[:,:,2].min(1)<h)&(t[:,:,2].max(1)>h)]
   nxt=np.roll(a,-1,1)
   i,k=np.where((nxt[:,:,2]>h)!=(a[:,:,2]>h))
   p=a[i,k];u=nxt[i,k]-p
   yield (p[:,:2]+u[:,:2]*((h-p[:,2])/u[:,2])[:,None]).reshape(-1,2,2)
im=Image.new('RGB',(1510,1010),'#faf9f5');draw=ImageDraw.Draw(im)
ink='#182f41';teal='#007469';red='#b84b32'
def text(x,y,title,n=22,c=ink,bold=False):
 font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial'+(' Bold' if bold else '')+'.ttf',n)
 draw.text((x,y),title,fill=c,font=font)
# Equal scales on the two axes.
def pt(x,d):return (round(1040+72*x),round(307+72*d))
text(45,30,'4160    /    Joyce Kilmer entrance',38,bold=True)
text(46,88,'Export sections at 1.36, 1.43 and 1.50 m above the street sill   •   Original station frame',23)
text(1048,38,'Round 3',24,red,True);text(1245,38,'Round 4',24,teal,True)
for d in [-1.5,0,2,4,6,8]:
 x,y=pt(-13,d);draw.line((x,y,1210,y),'#ccd5d6',2);text(24,y-13,str(d)+' m',18)
draw.rectangle([pt(-13,-1.18),pt(-1.35,1.22)],fill='#d8eee5')
for path,color in [('../round-3/model.glb',red),('model.glb',teal)]:
 for lines in section(path):
  for a,b in lines:
   if max(a[0],b[0])<-13 or min(a[0],b[0])>2.25 or min(a[1],b[1])>8.2 or max(a[1],b[1])<-1.8:continue
   draw.line([pt(max(-13,a[0]),a[1]),pt(max(-13,b[0]),b[1])],color,4)
for d0,d1,x in [(-1.5,1.29,-7.5),(-1.5,1.68,-3.22)]:
 a,y=pt(x,d0);u,v=pt(x,d1)
 draw.line((a,y,u,v),ink,2)
 for q in (y,v):draw.line((a-8,q,a+8,q),ink,3)
text(516,241,'2.79 m',20,teal,True);text(824,246,'3.18 m',20,teal,True)
text(120,255,'Clear passage',23,teal,True)
text(885,150,'New sill',20,teal,True)
for x in np.arange(canopy_left,inside-.08,.20):draw.line([pt(x,joint),pt(x+.1,joint)],ink,2)
text(730,447,'Underside fold',20)
text(264,472,'Freestanding piers',21,teal,True)
text(1210,486,'Old wall end',20,red,True)
text(1210,515,'d   5.55 m',20)
text(1210,790,'Trial wall end',20,teal,True)
text(1210,819,'d   7.97 m',20)
draw.line([pt(1.8,5.55),pt(2.24,5.55)],red,2)
draw.line([pt(1.8,7.97),pt(2.24,7.97)],teal,2)
text(138,630,'Grade dependency',27,bold=True)
text(138,682,'The proposed door seam moves 1.50 m inward.',24)
text(138,720,'Raise paving at the seam by 85 mm to H 36.670.',24)
text(138,758,'The approach remains a separate master edit.',24)
draw.line((138,873,498,873),ink,4)
for x in [138,498]:draw.line((x,866,x,881),ink,3)
text(138,889,'5 m',19)
text(950,940,'Street direction   ↓     •     Provisional geometry',22)
im.save('previews/section.png')
