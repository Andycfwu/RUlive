"""Check the rendered camera path and save an offline contact sheet."""
from PIL import Image,ImageDraw
from pathlib import Path
import numpy as np, json
from entries import S
files=sorted(Path('previews/motion').glob('move*.png'))
assert len(files)==21
sheet=Image.new('RGB',(1200,7*250))
frames=[];stats=[];records=[]
for i,p in enumerate(files):
 t=i/20
 eye=np.array([47-12*t,105.8-1.4*np.sin(np.pi*t),38.23])
 target=np.array([40,98.6,38.95])
 f=target-eye;f/=np.linalg.norm(f)
 right=np.cross(f,[0,0,1]);right/=np.linalg.norm(right)
 down=np.cross(f,right)
 im=Image.open(p).convert('RGB')
 assert im.size==(800,500)
 rgb=np.asarray(im).astype(float)
 assert rgb.std()>14
 def sample(x,d,z):
  v=np.array(S.pt(x,d,z))-eye
  u,y=np.rint(np.array([400,250])+np.array([v@right,v@down])*(250/np.tan(np.radians(24)))/(v@f)).astype(int)
  if u<5 or u>795 or y<5 or y>495:return None
  return int(np.median(rgb[y-4:y+5,u-4:u+5].mean(2)))
 rec=[sample(-1.76,0,37.9),sample(-2.76,.048,38.12),sample(-4.61,.16,37.8),sample(-1.35,.064,38.05)]
 stats.append(rec)
 records.append(dict(index=i,eye=eye.tolist(),target=target.tolist(),door=rec[0],sidelight=rec[1],panel=rec[2],stile=rec[3]))
 sheet.paste(im.resize((400,250)),(i%3*400,i//3*250))
 frames.append(im)
sheet.save('previews/motion.jpg',quality=90)
json.dump(records,open('motion.json','w'),indent=2)
for j in range(4):
 a=np.array([r[j] for r in stats],float)
 print(['door','sidelight','panel','stile'][j],a,'max second difference',np.nanmax(abs(np.diff(a,n=2))))
