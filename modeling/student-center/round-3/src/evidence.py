from PIL import Image
import numpy as np, csv,hashlib
from pathlib import Path
shots={'street':'IMG_0872.jpg','entrance':'4.jpg','court':'IMG_0885.JPG'}
# Reference regions expressed on 720px wide images. Mixed portrait of sun and shade.
areas={'street':{'long window':(158,234,302,272),'pale pier':(65,210,106,250),'green fascia':(470,137,497,147)},
 'entrance':{'soffit':(241,158,439,204),'left wall':(217,243,263,273),'door glass':(372,283,390,301)},
 'court':{'brick':(85,181,157,250),'shaded fixed bays':(276,228,435,291),'upper return':(512,152,582,227)}}
with open('photo-evidence.csv','w',newline='') as fh:
 out=csv.writer(fh);out.writerow(['view','capture_EXIF','focal_mm','width','height','sha256','patch','x0','y0','x1','y1','median_sRGB'])
 for shot,n in shots.items():
  path=Path('../.work')/n
  if not path.exists():raise RuntimeError('Restore cached Rutgers JPEG for '+shot+' from sources.csv')
  im=Image.open(path);ex=im.getexif().get_ifd(34665)
  for label,bounds in areas[shot].items():
   crop=tuple(round(x*im.width/720) for x in bounds)
   c=np.median(np.array(im.crop(crop)),axis=(0,1))
   out.writerow([shot,ex.get(36867),float(ex.get(37386)),*im.size,hashlib.sha256(path.read_bytes()).hexdigest(),label,*crop,'#%02X%02X%02X'%tuple(c.astype(int))])
