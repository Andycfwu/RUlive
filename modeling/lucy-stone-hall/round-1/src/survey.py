"""Read full tiles and recover only site-local returns for a vertical control check."""
from controls import *
import rasterio,laspy
from rasterio.windows import from_bounds
s=1200/3937
meta={}
for tag in rows(P/'coverage.csv'):
 name=tag['tile']
 base=ROOT/'phase-1a/cache' if name!='I8C9' else P.parents[1]/'_shared'
 with rasterio.open(base/tag['image']) as f:
  meta[name]=dict(crs=str(f.crs),bounds=list(f.bounds),nodata=f.nodata,valid=tag['valid_in'],total=tag['pixels_in'])
  assert f.crs.to_epsg()==6527 and tag['pixels_in']==tag['valid_in']
  if name=='I8C5':
   from PIL import Image
   window=from_bounds(155449/s,187453/s,155548/s,187537/s,f.transform)
   Image.fromarray((f.read([1,2,3],window=window).transpose(1,2,0)/256).astype('uint8')).save(R/'.work/court.png')
 with laspy.open(base/(name+'.laz')) as f:
  pieces=[]
  for l in f.chunk_iterator(1000000):
   x=np.asarray(l.x)*s-155000;y=np.asarray(l.y)*s-187000
   m=(x>425)&(x<575)&(y>330)&(y<570)&(np.asarray(l.withheld)==0)
   if m.any():pieces.append(np.c_[x[m],y[m],np.asarray(l.z)[m]*s,np.asarray(l.classification)[m]])
  pts=np.vstack(pieces)
  np.save(R/f'.work/{name}.npy',pts)
  inside=sh.contains_xy(ring,*pts[:,:2].T)
  meta[name]['class6']=int((inside&(pts[:,3]==6)).sum())
  meta[name]['class2']=int((inside&(pts[:,3]==2)).sum())
  print(name,meta[name],flush=True)
(R/'tiles.json').write_text(json.dumps(meta,indent=2)+'\n')
