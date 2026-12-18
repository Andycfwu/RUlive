from frame import *
p,I=scan()
x,d,h=p.T
for a,b,c,e in [(5.3,6.85,-6.9,-5.7),(6.85,7.72,-6.9,-5.7),(12.4,13.48,-1.35,1.43),(8,12.6,-7.5,-6.79),(28.96,30.3,-1.48,-.35),(2.2,6.7,-3.4,.5),(15,25,-6.8,0)]:
 q=p[(x>a)&(x<b)&(d>c)&(d<e)&(h>35.76)&(h<38.16)]
 if len(q): print(a,len(q),np.round(np.percentile(q,[1,50,99],axis=0),3))
for x0 in [-3,-2,-1,0,.5,1,1.5,5,7,9,12,14,15,28,41,42,42.5,43]:
 print('x',x0,end=' ')
 for D in [-6,-4,-2,-.25,.25,.75,1.4,2.2]:
  q=h[(abs(x-x0)<.5)&(abs(d-D)<.25)&(h<35.76)]
  print('%d'%round(1000*(np.median(q)-35)) if len(q)>8 else ' - ',end=' ')
 print()
import matplotlib.pyplot as plt
a=lidar();x,d,h,k=a.T
fig,ax=plt.subplots(figsize=(14,14))
ax.set_xlim(-8,52);ax.set_ylim(18,-42);ax.set_aspect('equal')
ax.set_xticks(np.arange(-8,53,2));ax.set_yticks(np.arange(-42,19,2))
ax.grid(alpha=.4)
for mn,mx in [(35.84,37),(37,38.8),(38.8,43),(43,56)]:
 v=(h>mn)&(h<mx)&((x<.3)|(x>42.3)|(d>0))
 ax.scatter(x[v],d[v],s=1,label=str(mn))
ax.legend()
fig.tight_layout();fig.savefig('build/tree.png')
for name,ats,ix in glb(source,lambda n:n.startswith(('Terrain / Fit','Site7 / carr','Trees / Trunk'))):
 print(name,list(ats),len(ix))
