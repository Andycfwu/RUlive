import numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter
import json
p=np.load('build/points.npy')
x,z=np.meshgrid(np.arange(-165,276,2),np.arange(149,274,2))
d,i=cKDTree(p[:,:2]).query(np.c_[x.ravel(),z.ravel()],k=12)
y=gaussian_filter(np.median(p[i,2],axis=1).reshape(x.shape),.72)
# Snap the northern row to the existing edge, then fade into the local samples.
edge=np.array(sorted(json.load(open('build/edge.json'))))
y[:3]+=np.array([[1],[.5],[.2]])*(np.interp(x[0],*edge.T)-y[0])
v=np.stack([x,y,z],2).reshape(-1,3).tolist()
faces=[]
w=x.shape[1]
for j in range(len(x)-1):
    for a in range(j*w,(j+1)*w-1):
        faces.extend([a,a+w,a+1,a+1,a+w,a+w+1])
rim=[j*w for j in range(len(x))]+list(range(len(v)-w+1,len(v)))+list(range(len(v)-w-1,0,-w))
for a,b in zip(rim,rim[1:]):
    t=len(v)
    v.extend([[v[k][0],-5.8,v[k][2]] for k in (a,b)])
    faces.extend([a,t,b,b,t,t+1])
print('Ground samples',len(p),'seam points',len(edge),'thresholds NAVD88')
for E,N in [(155356,187687),(155329,187616)]:
    print(E,N,35+y[(187700-N)//2,(E-155070)//2])
json.dump([v,faces],open('build/surface.json','w'))
