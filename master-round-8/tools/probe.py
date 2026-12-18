from site8 import *
from canopy import detect
def prior():
    obs=[np.array([q for *_,q,k in records()])]
    for n,t in geom(lambda n:n.startswith(('Trees /','Furniture /')) or n.endswith((' Planting','Furnishings',' Lights','Seating'))):
        if 'Crown' in n or 'leaves' in n: continue
        obs.append(t.reshape(-1,3)[:,:2])
    return np.concatenate(obs)
if __name__=='__main__':
 f=surface()
 a=prior()
 print('prior',a.shape)
 p=np.load(work/'cloud.npy',mmap_mode='r')
 items=detect(f,p,np.load(work/'bands.npy',mmap_mode='r'),a)
 print(Counter(zone(*x['q']) for x in items))
 path=cKDTree(a)
 for k,pts in [('club',[(-2.7,19.3),(-5.7,17),(-6.8,14),(-7,11),(-6.9,8),(-4.6,5.5),(-1.95,21.8),(2,24),(3.3,23),(-.5,10),(-2.06,1.25)]),('dining',[(-2.7,22),(-2.3,21.9),(-2.2,14.5),(2,7.3),(2.1,11.1),(-1.2,23.3)]),('beck',[(3.98,2.55)]),('abc',[(153.6,11),(155.2,11),(-110.86,-97.41)])]:
  for u,v in pts:
   q=world(k,u,v);print(k,u,v,round(path.query(q)[0],2),f.sample(q))
 o,m=frame(546.2,670.1,-36.3);p=p[(p[:,0]>490)&(p[:,1]>620)&(p[:,1]<715)]
 u,v=((p[:,:2]-o)@m.T).T
 a=(abs(u)<50)&(abs(v)<6.4)&(p[:,2]>40)&(p[:,2]<42.8)
 print('posts?',np.round(np.c_[u[a],v[a],p[a,2]][:35],1))
 for s in [-1,1]:
  a=(abs(u)<49)&(v*s<6.9)&(v*s>0)&(p[:,2]>42.8)
  print(np.percentile(u[a],[.1,99.9]),np.percentile(v[a],[.1,99.9]),np.linalg.lstsq(np.c_[u[a],v[a],np.ones(a.sum())],p[a,2],rcond=None)[0])
