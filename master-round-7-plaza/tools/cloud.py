from core import *
import laspy
f=Path('../phase-1a/cache/H8D8.laz')
points=[]
with laspy.open(f) as reader:
 for q in reader.chunk_iterator(800000):
  x=np.asarray(q.x)*(1200/3937)-155000;y=np.asarray(q.y)*(1200/3937)-187000
  keep=(x>70)&(x<350)&(y>545)&(y<900)&(q.withheld==0)
  points.append(np.c_[x[keep],y[keep],np.asarray(q.z)[keep]*(1200/3937),q.classification[keep],q.intensity[keep]])
p=np.vstack(points)
print(len(p));np.save('build/cloud.npy',p)
