from core import *
import rasterio as rio,matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator
from rasterio.windows import from_bounds
f=rio.open('../phase-1a/cache/H8D8_SE.tif');u=1200/3937
for l,b,r,t,n,s in [(170,570,310,710,'walks',10),(199,619,263,671,'arc',5),(110,768,215,869,'garden',5)]:
 w=from_bounds((155000+l)/u,(187000+b)/u,(155000+r)/u,(187000+t)/u,f.transform)
 a=f.read([1,2,3],window=w).transpose(1,2,0);fig,ax=plt.subplots(figsize=(11,10))
 ax.imshow(a/65535,extent=[l,r,b,t]);ax.xaxis.set_major_locator(MultipleLocator(s));ax.yaxis.set_major_locator(MultipleLocator(s));ax.grid(color='w',alpha=.35)
 fig.savefig('build/'+n+'.jpg',bbox_inches='tight',dpi=108)
