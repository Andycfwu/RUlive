from site8 import *
from PIL import Image,ImageDraw
from scipy import ndimage as nd
import pyproj
p=np.load(work/'cloud.npy',mmap_mode='r')
img=np.load(work/'bands.npy',mmap_mode='r')[:3]
f=surface()
tr=pyproj.Transformer.from_crs(4326,6526,always_xy=True)
photos={}
for r in csv.reader((root/'master-round-6/field-2026-12-17/meta.csv').open()):
 if r[2]:
  photos[int(r[0][-4:])]=np.array(tr.transform(-float(r[3]),float(r[2])))-offset
for i in [970,973,977,994,1020,1030,1031,1046]:print(i,photos[i],point('club',photos[i]))
def view(k,x,y,w,h,pix,fn):
 a,b=np.meshgrid(np.arange(x,x+w,1/pix),np.arange(y+h,y,-1/pix));u,v=(np.stack([a,b],-1)@frames[k][1]+frames[k][0]).transpose(2,0,1)
 rgb=img[:,((975-v)/.15).astype(int),((u+55)/.15).astype(int)].transpose(1,2,0)
 im=Image.fromarray(rgb);draw=ImageDraw.Draw(im)
 def xy(q):
  e,n=point(k,q);return (e-x)*pix,(y+h-n)*pix
 for i in range(0,w,2 if pix>12 else 50):
  draw.line((i*pix,0,i*pix,h*pix),'#888888');draw.text((i*pix,1),str(x+i),'yellow')
 for i in range(0,h,2 if pix>12 else 50):
  draw.line((0,i*pix,w*pix,i*pix),'#888888');draw.text((1,i*pix),str(y+h-i),'yellow')
 for d,_,_,r,q,label in records():
  t,l=xy(q);s=max(2,pix*.115)
  draw.ellipse((t-s,l-s,t+s,l+s),'#00ffff' if 'tree' in label or 'shrub' in label else '#ff4477')
 if pix>12:
  z=p[(p[:,3]==1)&(abs(p[:,0]-u.mean())<w+h)&(abs(p[:,1]-v.mean())<w+h)]
  z=z[z[:,2]<39]
  for e,n,h0,*_ in z:
   t,l=xy([e,n])
   if 0<t<im.width and 0<l<im.height:draw.ellipse((t-1,l-1,t+1,l+1),'yellow')
 for i,q in photos.items():
  t,l=xy(q);draw.text((t,l),str(i),'white',stroke_width=1,stroke_fill='black')
 im.save(work/(fn+'.jpg'),quality=93)
view('en',-50,315,650,655,2,'overview')
view('club',-12,0,24,26,33,'club')
view('dining',-12,0,24,26,33,'din')
view('beck',-8,0,16,18,35,'beck')
view('abc',-120,-104,18,24,33,'a')
