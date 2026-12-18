from site4176 import *
import sqlite3,rasterio as rio,pyproj,laspy
from pyproj.transformer import TransformerGroup
C=P/'cache';pyproj.datadir.append_data_dir(str(C.resolve()))
t=TransformerGroup(3424,6526,always_xy=True)
assert t.best_available
data=json.load(open(P/'sources/LIV.json'));assert data['spatialReference']['latestWkid']==3424
def ring(i):
 f=next(f for f in data['features'] if f['attributes']['BldgNum']==i)
 r=f['geometry']['rings']
 print(i,f['attributes']['BldgName'],f['attributes']['BldgAddr'])
 return np.array(t.transformers[0].transform(*np.array(r[0]).T)).T
db=sqlite3.connect('file:../../../phase-1a/results/plaza.gpkg?mode=ro&immutable=1',uri=True)
ref=sh.from_wkb(db.execute("select geom from Rutgers_footprints where block='B'").fetchone()[0][40:])
err=Polygon(ring(4178)).hausdorff_distance(ref);print('4178 B',err);assert err<.0001
xy=ring(4176); lsc=ring(4160)
assert np.max(abs(xy-verts))<1e-6 and np.max(abs(xy[[0,53]]-lsc[[47,48]]))<1e-6
p=Polygon(xy)
print('Origin',O,'area',p.area,'bounds',p.bounds,'joint',np.linalg.norm(xy[0]-xy[53]),'inverse',np.max(abs(en(uv)-xy)))
for key in ['building','ground']:
 with rio.open(P/f'results/{key}_navd88_m.tif') as r:
  print(key,r.crs,r.nodata,r.bounds,p.intersection(box(*r.bounds)).area)
  assert r.crs.to_epsg()==6526 and r.nodata==-9999
s=1200/3937
with laspy.open(C/'H8D8.laz') as f:
 h=f.header;print('USGS',h.parse_crs().name,h.mins*s,h.maxs*s)
 assert box(*(h.mins[:2]*s),*(h.maxs[:2]*s)).contains(p.buffer(8)) and h.parse_crs().sub_crs_list[0].to_epsg()==6527
 pts=[]
 for q in f.chunk_iterator(500000):
  x,y=np.asarray(q.x)*s,np.asarray(q.y)*s
  a,b,c,d=p.bounds
  m=(x>a-18)&(x<c+18)&(y>b-18)&(y<d+18)&(np.asarray(q.withheld)==0)
  pts.append(np.c_[(np.c_[x[m],y[m]]-O)@R.T,np.asarray(q.z)[m]*s,np.asarray(q.classification)[m]])
 ar=np.vstack(pts);np.save('.work/returns',ar)
 for k in [2,6]:
  q=ar[ar[:,3]==k,:2];print(k,'inside',sh.contains_xy(Polygon(uv),*q.T).sum())
with rio.open(C/'H8D8_SE.tif') as r:
 print('NJ',r.crs,r.nodata,r.bounds,r.res)
 assert r.crs.to_epsg()==6527
 j,i=np.indices((1536,840))
 e,n=(en(np.stack([i/12-35,5-j/12],2))/s).transpose(2,0,1)
 a,b=(~r.transform)*(e,n)
 assert a.min()>0 and b.min()>0 and a.max()<r.width and b.max()<r.height
 y,x=b.astype(int),a.astype(int)
 valid=r.dataset_mask()[y,x]>0
 print('mask valid',valid.sum(),valid.size);assert valid.all()
 im=Image.fromarray((r.read([1,2,3])[:,y,x]//256).astype('uint8').transpose(1,2,0))
def pix(x,y):return ((x+35)*12,(5-y)*12)
im.save('.work/aerial.png')
d=ImageDraw.Draw(im)
def grid(d):
 d.line([pix(*p) for p in uv],'cyan',2)
 for i,q in enumerate(uv[:-1]):d.text(pix(*q),str(i),'yellow',stroke_width=1,stroke_fill='black')
 for x in range(-30,35,5):
  for y in range(-115,1,5):d.text(pix(x,y),f'{x},{y}','white',anchor='mm',stroke_width=1,stroke_fill='black')
grid(d);im.save('.work/uv.jpg',quality=92)
a=Image.new('RGB',im.size,'#1b2133');d=ImageDraw.Draw(a)
for x,y,h,k in ar:
 if k==2:d.circle(pix(x,y),1.6,'#708391')
 if k==6:d.circle(pix(x,y),2,'hsl(%d,78%%,58%%)'%(int((h-37)*22)%360))
grid(d);a.save('.work/roof.png')
