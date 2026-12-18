from site8 import *
from PIL import Image,ImageDraw
from scipy.ndimage import gaussian_filter, maximum_filter
import sys
p=np.load(work/'cloud.npy',mmap_mode='r')
h=np.load(work/'height.npz')
can=h['above']
im=Image.fromarray(np.uint8(np.clip(can*13,0,255))).convert('RGB')
d=ImageDraw.Draw(im)
for n,t in geom(lambda n:n in ['Trees / Trunks','Trees / Southern stems'] or n.endswith(' Planting')):
 a=t.reshape(-1,3)
 for x,y,h0 in a[::10]:
  d.point(((x+55)*2,(975-y)*2),fill=(245,60,50))
for k in range(0,605,50):
 d.text((2*(55+k),12),str(k),'yellow');d.text((110,2*(975-k-300)),str(k+300),'yellow')
im.save(work/'can.png')
if __name__=='__main__':
 f=surface()
 for k,x,y,w,h in [('club',-6,0,12,33),('dining',-6,0,12,23),('beck',-6,0,12,18),('abc',150,6,12,17),('en',402,481,25,18)]:
  print(k)
  for j in range(y+h,y-1,-1):
   q=np.array([world(k,i,j) for i in range(x,x+w+1)])
   heights,n=f.query(q)
   print(j,''.join(next((i for t,i in [('Lawn','.'),('Brick','b'),('Walk','w'),('Concrete','c'),('Sand','s'),('Mulch','m'),('Paver','p'),('Turf','.'),('Passage','P'),('Landing','L'),('Beds','.'),('Plaza','*'),('Plinth','!')] if t in name),'-')for name in n),round(heights[w//2],2))
