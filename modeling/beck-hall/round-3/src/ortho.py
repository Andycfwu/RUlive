from contact import *
import rasterio as rio
from PIL import Image,ImageDraw
w=edge(19)
with rio.open(TOP/'phase-1a/cache/H8D8_SE.tif') as f:
 p=grid(w.p);q=np.indices((600,880)).reshape(2,-1).T/40
 en=p+(q[:,1:]-1)*w.x@B+(q[:,:1]-1)*w.d@B
 x,y=np.array((~f.transform)*(en*3937/1200).T).astype(int)
 img=Image.fromarray(np.uint8(f.read((1,2,3),window=((y.min(),y.max()+1),(x.min(),x.max()+1)))[:,y-y.min(),x-x.min()].T.reshape(600,880,3)/256))
 d=ImageDraw.Draw(img)
 for i in range(21):d.text((40+i*40,24),str(i));d.line((40+i*40,38,40+i*40,45),'yellow',2)
 img.save('.work/scan4.png')
