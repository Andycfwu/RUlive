from base import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
import mesh
fig,axs=plt.subplots(3,2,figsize=(15,13),layout='constrained')
for (tag,_),ax in zip(frames.items(),axs.flat):
 ax.set_title(tag);ax.set_aspect('equal');ax.set_xticks(np.arange(-24,33,2));ax.grid(alpha=.5)
 ax.set_xlim((-13,32) if tag=='carr' else (-11,11));ax.set_ylim(-4,15 if tag=='carr' else 10)
for name,attrs,idx in glb(host,lambda n:select(n) or n=='Trees / Southern stems'):
 p=attrs['POSITION']; print(name,len(idx))
 for tag,ax in zip(frames,axs.flat):
  q=loc(tag,p[:,[0,2]])
  if 'stems' in name:ax.scatter(*q.T,s=.5,c='k');continue
  col='#aac581' if 'Lawn' in name else '#ce8c73' if ('Piazza' in name or 'plazas' in name or 'apron' in name) else '#bec9d7'
  sel=(np.abs(q[idx].mean(1))<50).all(1)
  ax.add_collection(PolyCollection(q[idx[sel]],facecolors=col,edgecolors='none'))
  if tag=='patio' and 'Lawns' in name:print('patio H',np.percentile(p[np.linalg.norm(q-[0,3],axis=1)<5,1]+35,[0,50,100]))
for tag,ax in zip(frames,axs.flat):
 for k,p in json.load(open('../master-round-6/build/maps.json'))['buildings'].items():
  for rings in p:
   xy=loc(tag,(np.array(rings[0])-[235,849])*[1,-1]);ax.plot(*xy.T,color='#112536',lw=2)
fig.savefig('build/maps.png',dpi=93)
os.chdir('../master-round-6/field-2026-12-17')
fig,axs=plt.subplots(2,2,figsize=(14,9),layout='constrained')
for name,angle,ax in zip(mesh.names,[-24,52,32,-29],axs.flat):
 p,i,_=mesh.read(name)
 a=np.radians(angle);q=p[:,[0,2]]@np.array([[np.cos(a),-np.sin(a)],[np.sin(a),np.cos(a)]])
 sel=(p[:,1]<.75) if name!='Beck NE' else p[:,1]<1.8
 ax.scatter(*q[sel].T,c=p[sel,1],s=.25,vmax=.4 if name!='Beck NE' else 1.3,cmap='turbo')
 ax.scatter(*q[(p[:,1]>1.9)&(p[:,1]<2.65)].T,c='k',s=.4)
 ax.set_aspect('equal');ax.set_title(name);ax.grid(alpha=.45);ax.set_xticks(np.arange(np.floor(q[:,0].min()),q[:,0].max(),2))
fig.savefig('../../master-round-7/build/scans.png',dpi=100)
