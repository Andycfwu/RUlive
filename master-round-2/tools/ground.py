"""Sample USGS class 2 returns in the southern extension of the plaza grid."""
import laspy
import numpy as np
s=1200/3937
pts=[]
high=[]
for tile in ('H8D8','I8C5'):
    with laspy.open('../phase-1a/cache/'+tile+'.laz') as f:
        for q in f.chunk_iterator(500000):
            x=np.asarray(q.x)*s-155235
            z=187849-np.asarray(q.y)*s
            mask=(x>=-172)&(x<=282)&(z>=140)&(z<=280)&(np.asarray(q.withheld)==0)
            k=np.asarray(q.classification)
            elev=np.asarray(q.z)*s-35
            m=mask&np.isin(k,[1,3,4,5])
            high.append(np.c_[x[m],z[m],elev[m],k[m]])
            mask &= k==2
            pts.append(np.c_[x[mask],z[mask],np.asarray(q.z)[mask]*s-35])
np.save('build/points',np.vstack(pts))

np.save('build/high',np.vstack(high))
