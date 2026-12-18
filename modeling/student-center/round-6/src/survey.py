import numpy as np, shapely as sh,json,sqlite3,pyproj,rasterio as rio,laspy
from shapely.ops import transform
from shapely.geometry import Polygon,box
from pyproj.transformer import TransformerGroup
from pathlib import Path
from PIL import Image,ImageDraw
P=Path('../../../phase-1a')
C=P/'cache'
pyproj.datadir.append_data_dir(str(C.resolve()))
t=TransformerGroup(3424,6526,always_xy=True)
assert t.best_available
data=json.load(open(P/'sources/LIV.json'))
assert data['spatialReference']['latestWkid']==3424
def get(n):
 rings=next(f for f in data['features'] if f['attributes']['BldgNum']==n)['geometry']['rings']
 p=Polygon()
 for r in rings:p=p.symmetric_difference(Polygon(r))
 return transform(t.transformers[0].transform,p)
db=sqlite3.connect('file:../../../phase-1a/results/plaza.gpkg?mode=ro&immutable=1',uri=True)
apt={k:sh.from_wkb(g[40:]) for k,g in db.execute('select block,geom from Rutgers_footprints')}
print('B Hausdorff',get(4178).hausdorff_distance(apt['B']))
p=get(4160)
assert p.geom_type=='Polygon' and not p.interiors
print(p.bounds,p.area)
for k in ['ground','building']:
 with rio.open(P/f'results/{k}_navd88_m.tif') as r:
  assert r.crs.to_epsg()==6526 and r.nodata==-9999
  y,x=np.where(r.read(1)!=r.nodata)
  print(k,r.bounds,p.intersection(box(*r.bounds)).area,sh.contains_xy(p,*r.xy(y,x)).sum())
A=np.radians(-36)
R=np.array([[np.cos(A),np.sin(A)],[-np.sin(A),np.cos(A)]])
xy=np.array(p.exterior.coords)
O=xy[0]+((xy-xy[0])@R.T).min(0)@R
uv=(xy-O)@R.T
np.savez('.work/site',O=O,R=R,uv=uv)
print(O,uv.max(0))
s=1200/3937
for name in ['H8D8','I8C5']:
 with laspy.open(C/(name+'.laz')) as f:
  h=f.header
  print(name,h.mins*s,h.maxs*s,h.parse_crs().name)
  if not box(*(h.mins[:2]*s),*(h.maxs[:2]*s)).intersects(p.buffer(12)):continue
  pts=[]
  for q in f.chunk_iterator(500000):
   x,y=np.asarray(q.x)*s,np.asarray(q.y)*s
   a,b,c,d=p.bounds
   m=(x>a-12)&(x<c+12)&(y>b-12)&(y<d+12)&(np.asarray(q.withheld)==0)
   pts.append(np.c_[(np.c_[x[m],y[m]]-O)@R.T,np.asarray(q.z)[m]*s,np.asarray(q.classification)[m]])
  np.save('.work/'+name,np.vstack(pts))
x,y,z,k=np.load('.work/H8D8.npy').T
from collections import Counter
print(Counter(z[k==6].round(1)).most_common(16))
with rio.open(C/'H8D8_SE.tif') as r:
 print(r.crs,r.bounds,r.nodata)
 assert r.crs.to_epsg()==6527
 j,i=np.indices((960,760))
 e,n=((np.stack([i/8-8,112-j/8],2)@R+O)/s).transpose(2,0,1)
 a,b=(~r.transform)*(e,n)
 assert a.min()>0 and b.min()>0 and a.max()<r.width and b.max()<r.height
 im=Image.fromarray((r.read([1,2,3])[:,b.astype(int),a.astype(int)]//256).astype('uint8').transpose(1,2,0))
for mode in ['ortho','levels']:
 if mode=='levels':
  im=Image.new('RGB',im.size,'#273540')
  d=ImageDraw.Draw(im)
  for u,v,h,l in zip(x,y,z,k):
   if l==6:d.circle(((u+8)*8,(112-v)*8),2,'hsl(%d,70%%,55%%)'%int((h-40)*27%360))
  for u in range(0,81,5):
   for v in range(0,106,5):
    m=(abs(x-u)<2.5)&(abs(y-v)<2.5)
    for l in (6,2):
     if (m&(k==l)).sum()>8:
      d.text(((u+8)*8,(112-v)*8),'%.1f'%np.median(z[m&(k==l)]),('white' if l==6 else 'gold'),anchor='mm',stroke_width=1,stroke_fill='black');break
 d=ImageDraw.Draw(im)
 d.line([((u+8)*8,(112-v)*8) for u,v in uv],'cyan')
 for a in range(0,110,5):
  d.text((20,(112-a)*8),str(a));d.text(((a+8)*8,935),str(a))
 if mode=='ortho':
  for a,(u,v) in enumerate(uv[:-1]):d.text(((u+8)*8,(112-v)*8),str(a),'yellow',stroke_width=1,stroke_fill='black')
 im.save('.work/'+mode+'.png')
