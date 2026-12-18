"""Surface intersections between independent site groups and the exterior shell."""
from frame import *
from itertools import combinations
fn=base/'assets/Livingston.glb'
parts={};walls=[]
for n,m,t in read(fn,lambda n:n.startswith(('Carr / ','RUL_CARR_'))):
 if n.startswith('Carr / '):parts[n]=t
 elif n!='RUL_CARR_F006_Flags':walls.append(t)
parts['Library']=np.vstack(walls)
def intersects(a,b):
 # Separating axis theorem. Narrow phase only on overlapping 3D bounds.
 bounds=lambda t: sh.box(*np.hstack((t.min(1)[:,:2],t.max(1)[:,:2])).T)
 tree=sh.STRtree(bounds(b))
 u,v=tree.query(bounds(a))
 mask=(a[u,:,2].min(1)<=b[v,:,2].max(1)) & (a[u,:,2].max(1)>=b[v,:,2].min(1))
 a,b=a[u[mask]],b[v[mask]]
 da,db=[t-np.roll(t,1,axis=1) for t in (a,b)]
 na,nb=[np.cross(d[:,0],d[:,1]) for d in (da,db)]
 axes=[na,nb]+[np.cross(x,y) for x in da.transpose(1,0,2) for y in db.transpose(1,0,2)]
 for d,n in ((da,na),(db,nb)):
  axes.extend(np.cross(n,e) for e in d.transpose(1,0,2))
 ok=np.ones(len(a),bool)
 for axis in axes:
  x,y=[np.einsum('ijk,ik->ij',t,axis) for t in (a,b)]
  ok&=(x.min(1)<=y.max(1))&(y.min(1)<=x.max(1))
 return a[ok]
results={}
for k,j in combinations(parts,2):
 a=intersects(parts[k],parts[j])
 results[k+' vs '+j]=len(a)
 if len(a):print(k,j,len(a),a.min((0,1)),a.max((0,1)))
Path('assets/intersections.json').write_text(json.dumps(results,indent=2))
assert not any(results.values())
print(len(results),'clear group pairs')
