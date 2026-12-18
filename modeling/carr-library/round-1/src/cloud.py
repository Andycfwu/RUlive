from data import *
import laspy
cache=ROOT/'.work/cloud.npy'
if not cache.exists():
    blocks=[]
    with laspy.open(TOP/'phase-1a/cache/H8D8.laz') as f:
        assert [c.to_epsg() for c in f.header.parse_crs().sub_crs_list]==[6527,6360]
        for a in f.chunk_iterator(1500000):
            x,y,z=(np.asarray(b)*1200/3937 for b in (a.x,a.y,a.z))
            k=(x>155245)&(x<155380)&(y>187468)&(y<187599)&(np.asarray(a.withheld)==0)
            blocks.append(np.c_[uv(np.c_[x[k],y[k]]),z[k],np.asarray(a.classification)[k],np.asarray(a.intensity)[k]])
    np.save(cache,np.vstack(blocks))
cloud=np.load(cache)
