"""Inspect elevated clusters over the southern site, never treat them as surveyed stems."""
from site_data import *
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter, maximum_filter
from PIL import Image,ImageDraw
p=np.load('build/points.npy')
q=np.load('build/high.npy')
h=q[:,2]-p[cKDTree(p[:,:2]).query(q[:,:2])[1],2]
mask=(h>2.2)&(h<27)&(q[:,1]>150)&(q[:,1]<273)&(q[:,0]>-165)&(q[:,0]<275)
q,h=q[mask,:2],h[mask]
mask=~sh.contains_xy(sh.union_all(list(buildings.values())).buffer(2.8),*q.T)
q,h=q[mask],h[mask]
freq=np.zeros((126,442))
np.add.at(freq,((q[:,1]-149).astype(int),(q[:,0]+165).astype(int)),1.)
blur=gaussian_filter(freq,1.6)
centers=np.argwhere((blur==maximum_filter(blur,size=9))&(blur>1.4))[:,::-1]+[-164.5,149.5]
from context import aerial
im=aerial(); draw=ImageDraw.Draw(im)
def pix(p):return ((p[0]+165)*3,(p[1]-109)*3)
for v in q:draw.point(pix(v),'#00ffdc')
potential=[]
for v in centers:
    m=np.linalg.norm(v-q,axis=1)<4.7
    if m.sum()<48 or np.percentile(h[m],95)<3.3:continue
    radius=np.percentile(np.linalg.norm(q[m]-v,axis=1),85)
    height=np.percentile(h[m],95)
    i=len(potential)
    x,y=pix(v)
    draw.ellipse((x-radius*3,y-radius*3,x+radius*3,y+radius*3),outline='orange',width=2)
    draw.text((x-5,y-5),str(i),fill='white',stroke_fill='black',stroke_width=1)
    potential.append([*v,height,radius,int(m.sum())])
print(len(potential))
Path('build/clusters.json').write_text(json.dumps(potential))
im.save('build/clusters.png')
