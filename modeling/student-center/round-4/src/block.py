import numpy as np,shapely as sh
from shapely.geometry import Polygon,box
from PIL import Image,ImageDraw,ImageFont
globals().update(np.load('.work/site.npz'))
# separate canopy and the open forecourt from occupied space
outline=Polygon([ *uv[1:23],[56.4,25.2],[56.4,7.9],*uv[39:83],[35,87.3],[35,98.7]])
low=outline.intersection(sh.union_all([box(-5,46.7,30,115),box(30,24,48.6,115),box(48.6,42,90,115),box(27,-2,60,10),box(54,8,60,25.4)]))
high=outline-low
bays=low.intersection(box(20,49,23.88,83))
low=low-bays
if __name__=='__main__':
 im=Image.open('.work/ortho.png')
 d=ImageDraw.Draw(im)
 for shape,color in [(high,'#ff6853'),(low,'#fff570')]:
  for p in sh.get_parts(shape):
   d.line([((x+8)*8,(112-y)*8) for x,y in p.exterior.coords],color,3)
 im.save('previews/block.png')
