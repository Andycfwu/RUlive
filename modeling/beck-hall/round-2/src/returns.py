"""Check outlying roof returns against the original 2023 cloud without resampling it."""
from data import *
import laspy
path = ROOT/'.work/returns.npy'
if not path.exists():
    blocks=[]
    with laspy.open(TOP/'phase-1a/cache/H8D8.laz') as f:
        assert [c.to_epsg() for c in f.header.parse_crs().sub_crs_list]==[6527,6360]
        for a in f.chunk_iterator(1500000):
            x,y,z = (np.asarray(s)*1200/3937 for s in (a.x,a.y,a.z))
            k=(x>155085)&(x<155130)&(y>187555)&(y<187590)&(np.asarray(a.withheld)==0)
            blocks.append(np.c_[uv(np.c_[x[k],y[k]]),z[k],np.asarray(a.classification)[k]])
    np.save(path,np.vstack(blocks))
p=np.load(path)
def stats(title,k):
    q=p[k]
    print(title,len(q), 'H quantiles 0/10/50/90/100',np.quantile(q[:,2],[0,.1,.5,.9,1]).round(3) if len(q) else '-',
          'class6',sum(q[:,3]==6))
x,y,z,c=p.T
a=(x>10.5)&(x<15.5)&(y>-13)&(y<-5)
for l,h in [(46,50),(50,50.9),(50.9,60)]:
    stats('R04 vicinity '+str(l),a&(z>=l)&(z<h))
print('high XYH',p[a&(z>50.9)][:15].round(3))
w=edge(18)
s=(p[:,:2]-w.p)@w.x
d=(p[:,:2]-w.p)@w.d
for l,h in [(.1,.7),(.7,1.5),(1.5,2.5),(2.5,5.25)]:
    stats('F018 offset '+str(l),(s>2.4)&(s<12.5)&(d>=l)&(d<h)&(z>36)&(z<41))
