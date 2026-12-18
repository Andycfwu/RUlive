from frame import *
import matplotlib.pyplot as plt
p,ix=scan(); x,y,h=p.T
fig,axs=plt.subplots(6,1,figsize=(14,14))
for ax,(a,b,L,R,A,C) in zip(axs,[(x,y,8.72,9.2,0,12.5),(x,y,11.74,12.29,3.9,12.5),(x,y,10.17,10.72,2.7,12.4),(y,x,2.5,2.99,9.75,18.25),(y,x,4.24,4.76,11.6,17.9),(y,x,11.65,12.25,8.45,12.6)]):
 m=(a>L)&(a<R)&(b>A)&(b<C)
 ax.scatter(b[m],h[m],s=.45,c=a[m],cmap='turbo')
 ax.set_xlim(A,C);ax.set_ylim(34,38.15 if L in [8.72,11.65] else 37.4)
 ax.set_xticks(np.arange(A,C,.25));ax.set_yticks(np.arange(34,ax.get_ylim()[1],.25));ax.tick_params(labelsize=7);ax.grid(alpha=.28)
fig.tight_layout();fig.savefig('build/walls.png',dpi=123)
