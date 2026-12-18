from common import *
import matplotlib.pyplot as plt
ft=1200/3937
im,ax=plt.subplots(figsize=(16,9))
for folder in [root/'phase-1a/cache',pack/'_shared']:
 for path in folder.glob('*_??.tif'):
  with rasterio.open(path) as f:
   a,b,c1,d=np.array(f.bounds)*ft
   if a>155540 or b>187710:continue
   rgb=f.read((1,2,3),out_shape=(3,1800,1800)).transpose(1,2,0)
   ax.imshow(rgb/65535,extent=[a,c1,b,d])
for k in names:ax.plot(*polys[k].exterior.xy,color='yellow',lw=.6)
ax.set_aspect('equal');ax.set_xlim(154940,155530);ax.set_ylim(187350,187705)
ax.set_xticks(np.arange(154950,155540,25));ax.set_yticks(np.arange(187350,187710,25));ax.grid(alpha=.25)
ax.ticklabel_format(useOffset=False);im.tight_layout();im.savefig(here/'build/survey.png',dpi=102)
