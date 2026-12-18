"""Working aerial backdrop for tracing and cluster review. Excluded from both exports."""

from pathlib import Path
cache=Path("../phase-1a/cache")
from PIL import Image
import numpy as np
import rasterio
def aerial():
    path=Path('build/context.png')
    if not path.exists():
        i,j=np.indices((492,1320))
        # NJ imagery in US survey feet, sampled on the project working grid.
        scale=1200/3937
        e,n=(155070+j/3)/scale,(187740-i/3)/scale
        pixels=np.zeros((492,1320,3),dtype='uint8')
        for name in ['H8D8_SE','I8C5_SW']:
            with rasterio.open(cache/(name+'.tif')) as src:
                u,v=~src.transform*(e,n)
                valid=(u>=0)&(u<src.width)&(v>=0)&(v<src.height)
                row,col=v[valid].astype(int),u[valid].astype(int)
                y,x=row.min(),col.min()
                block=src.read([1,2,3],window=((y,row.max()+1),(x,col.max()+1)))
                colors=block[:,row-y,col-x].T
                if colors.dtype.itemsize>1: colors=colors//256
                pixels[valid]=colors
        Image.fromarray(pixels).save(path)
    return Image.open(path)
if __name__=='__main__':
    aerial()
