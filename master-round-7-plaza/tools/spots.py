from core import *
from scipy.spatial import cKDTree
from scipy.sparse.csgraph import connected_components
from scipy.sparse import csr_matrix
p=np.load('build/cloud.npy')
t=street(p[:,:2]);p1=p[(t[:,0]>-120)&(t[:,0]<-72)&(t[:,1]>-150)&(t[:,1]<-78)]
x,y=street(p1[:,:2]).T
for v in [-138,-135,-132,-125,-118,-111,-104,-96,-88]:
 print(v,' '.join(f'{u}={np.percentile(p1[h,2],35):.2f}' for u in [-110,-106,-104,-102,-98,-94,-92,-91,-90,-89,-87,-84,-81] if (h:=(abs(x-u)<.46)&(abs(y-v)<2)&(p1[:,2]<38)).any()))
g=old()
p=p[(p[:,0]>140)&(p[:,0]<315)&(p[:,1]>570)&(p[:,1]<710)&(p[:,2]>38.3)&(p[:,2]<43)&(p[:,3]!=6)]
tree=cKDTree(p[:,:2]);m=tree.sparse_distance_matrix(tree,.56,output_type='coo_matrix');count,lab=connected_components(m)
for j,num in enumerate(np.bincount(lab)):
 if num<3 or num>36:continue
 t=p[lab==j];q=t[:,:2].mean(0);H,n=g.hit(q);z=t[:,2]-H
 if 3.4<np.median(z)<5.55 and np.ptp(t[:,:2],axis=0).max()<1.2:
  print(q.round(2),num,np.percentile(z,[10,90]).round(2),n[-10:])
