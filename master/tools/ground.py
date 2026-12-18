"""Sample USGS class 2 returns in the southern extension of the plaza grid."""
import laspy
import numpy as np
s=1200/3937
pts=[]
for tile in ('H8D8','I8C5'):
    with laspy.open('../phase-1a/cache/'+tile+'.laz') as f:
        for q in f.chunk_iterator(500000):
            x=np.asarray(q.x)*s-155235
            z=187849-np.asarray(q.y)*s
            mask=(x>=-172)&(x<=282)&(z>=140)&(z<=280)&(np.asarray(q.classification)==2)&(np.asarray(q.withheld)==0)
            pts.append(np.c_[x[mask],z[mask],np.asarray(q.z)[mask]*s-35])
np.save('build/points',np.vstack(pts))
