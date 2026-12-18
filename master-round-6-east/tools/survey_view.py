from common import *
import matplotlib.pyplot as plt
ft=1200/3937
im,ax=plt.subplots(figsize=(14,12))
for folder in [root/'phase-1a/cache',pack/'_shared']:
 for path in folder.glob('*_??.tif'):
  with rasterio.open(path) as f:
   a,b,c1,d=np.array(f.bounds)*ft
   if a>155620 or b>187710:continue
   rgb=f.read((1,2,3),out_shape=(3,1800,1800)).transpose(1,2,0)
   ax.imshow(rgb/65535,extent=[a,c1,b,d])
for k in [4146,4176,4147,4153]:ax.plot(*polys[k].exterior.xy,color='yellow',lw=.6)
for g in sh.get_parts(walk):
 if g.geom_type=="Polygon":ax.plot(*g.exterior.xy,color="cyan",lw=.42)
ax.set_aspect('equal');ax.set_xlim(155220,155600);ax.set_ylim(187310,187585)
ax.set_xticks(np.arange(154950,155620,25));ax.set_yticks(np.arange(187325,187586,25));ax.grid(alpha=.25)
ax.ticklabel_format(useOffset=False);im.tight_layout();im.savefig(here/'build/survey.png',dpi=102)
