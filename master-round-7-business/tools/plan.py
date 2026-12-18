from frame import *
import rasterio as rio
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
def plan(fn=source,dst='build/old.png',mode=0,bounds=(-68,108,-69,60),size=17):
 x,X,y,Y=bounds
 fig,ax=plt.subplots(figsize=(size,size*(Y-y)/(X-x)+.65));ax.set_aspect('equal')
 if mode==1:
  a,b=np.meshgrid(np.arange(x,X,.11),np.arange(y,Y,.11))
  e,n=en(np.stack([a,b],-1)).transpose(2,0,1)*3937/1200
  rgb=np.zeros(a.shape+(3,),np.uint8)
  for f in list(shared.glob('*.tif'))+list((root/'phase-1a/cache').glob('*_S?.tif')):
   t=rio.open(f)
   i,j=((e-t.bounds.left)*2).astype(int),((t.bounds.top-n)*2).astype(int)
   idx=(i>=0)&(i<t.width)&(j>=0)&(j<t.height)
   if not idx.any():continue
   u,v=i[idx],j[idx]
   r=t.read([1,2,3],window=((v.min(),v.max()+1),(u.min(),u.max()+1)))
   rgb[idx]=r[:,v-v.min(),u-u.min()].T*(255./np.iinfo(r.dtype).max)
  ax.imshow(rgb,origin='lower',extent=bounds)
 else:
  for name,m,t in read(fn,lambda n:audit.terrain(n) or n.startswith(('Rock /','Beck /','Trees /'))):
   t=local(t)
   color='#888888' if 'Asphalt' in name or 'Street' in name else '#c2d999' if 'Lawn' in name or 'Turf' in name else '#ddd9ce' if 'Walk' in name else '#b97c62' if 'Brick' in name else '#745747' if 'Bed' in name else '#1e5932' if 'Planting' in name else '#f9eddd'
   ax.add_collection(PolyCollection(t[:,:,:2],facecolors=color,edgecolors='none'))
  for name,m,t in read(fn,lambda n:n.startswith(('RUL_RBS_','RUL_BECK_'))):
   t=t[(t[:,:,2].min(1)<38)&(t[:,:,2].max(1)>38)]
   ax.add_collection(PolyCollection(t[:,:,:2],facecolors='#463735',edgecolors='#463735',linewidth=.45))
 for r in contacts:
  if r['point']=='sill':ax.plot(*r['p'],'ro',ms=3)
 ax.set_xticks(np.arange(x,X,5));ax.set_yticks(np.arange(y,Y,5));ax.set_xlim(x,X);ax.set_ylim(y,Y)
 ax.grid(alpha=.24);fig.tight_layout();fig.savefig(dst)
if __name__=='__main__':
 plan(source,'build/photo.png',1,(-20,145,-40,90));plan(bounds=(-20,145,-40,90))
