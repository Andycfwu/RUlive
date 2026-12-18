"""Find candidate class 6 masses outside mapped buildings. No interpolation or wall inference."""
from survey import *
def outside(k):
 folder=base.parent/str(k)/'measurements';p=polys[k]
 data=np.genfromtxt(folder/'surface_cells.csv',delimiter=',',skip_header=1,usecols=(0,1,2,3))
 data=data[data[:,3]==6]
 e,n,h,g=data.T
 a,b,c,d=p.buffer(10).bounds
 x=(2*(e-int(a))).astype(int);y=(2*(n-int(b))).astype(int)
 sites=p.buffer(7).difference(p.buffer(1.5))
 sites=sites.difference(sh.union_all([q.buffer(1.5) for i,q in polys.items() if i!=k and q.distance(p)<10]))
 sel=sh.contains_xy(sites,e,n)
 occupied=np.zeros((y.max()+1,x.max()+1),dtype=bool)
 occupied[y[sel],x[sel]]=1
 labels,count=label(occupied,np.ones((3,3)))
 groups=labels[y,x];rows=[]
 ring=rings[k][0]
 for code in range(1,count+1):
  s=groups==code
  if s.sum()<20:continue
  center=sh.Point(e[s].mean(),n[s].mean())
  edge=np.argmin([sh.LineString([i,j]).distance(center) for i,j in zip(ring[:-1],ring[1:])])
  rows.append([edge,s.sum(),*stats(h[s]),min(e[s]),min(n[s]),max(e[s]),max(n[s]),r3(np.max(sh.distance(p,sh.points(e[s],n[s]))))])
 rows.sort(key=lambda r:-r[1])
 writer(folder/'projections.csv','nearest_edge cells H p10 p90 min_E min_N max_E max_N max_offset',rows)
 print(k,len(rows),rows[:3])
for k in map(int,sys.argv[1:]):outside(k)
