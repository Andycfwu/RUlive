from data import *
import laspy
w=edge(19)
cache=ROOT/'.work/cloud.npy'
if not cache.exists():
 vals=[]
 with laspy.open(TOP/'phase-1a/cache/H8D8.laz') as f:
  assert [c.to_epsg() for c in f.header.parse_crs().sub_crs_list]==[6527,6360]
  for r in f.chunk_iterator(1500000):
   x,y,z=[np.asarray(c)*1200/3937 for c in (r.x,r.y,r.z)]
   m=(abs(x-155095)<28)&(abs(y-187596)<25)&(np.asarray(r.withheld)==0)
   a=(uv(np.c_[x[m],y[m]])-w.p)@np.stack([w.x,w.d]).T
   vals.append(np.c_[a,z[m],np.asarray(r.classification)[m]])
 p=np.concatenate(vals)
 np.save(cache,p)
p=np.load(cache)
s,d,h,c=p.T
if __name__=='__main__':
 for i in range(0,24):
  print(i/2,''.join('%5.1f'%np.median(b) if len(b:=h[(abs(s-j/2)<.25)&(abs(d-i/2)<.25)&(h<39)]) else '    .' for j in range(12,29)))
