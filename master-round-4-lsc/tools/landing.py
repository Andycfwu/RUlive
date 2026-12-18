"""Replace a bounded portion of both grade meshes. Keep the adjacent faces and interpolate the clip edges."""
from grounds import *
from scipy.spatial import Delaunay
patch=sh.box(-8.15,-2.5,2.15,10.22)
core=sh.box(-8,-2.25,1.8,10)
grid={(float(r['x']),float(r['d'])):float(r['target_H']) for r in table('approach')[5:]}
xs,ds=[sorted(set(q[i] for q in grid)) for i in range(2)]
assert len(xs)*len(ds)==len(grid)
controls=dict(grid)
for r in table('grade'):
 q=float(r['x']),float(r['d'])
 if core.covers(sh.Point(q)):controls[q]=float(r['target_H'])
for r in csv.DictReader(open('../master-round-3/sources/stations.csv')):
 if r['station']=='end_wall_out':controls.setdefault((float(r['x']),float(r['d'])),float(r['target_H']))
meshes={};edge={};old={};near=[]
def key(q):return tuple(np.round(q[:2],8))
def oriented(t):
 if np.linalg.det(t[:2,:2]-t[2,:2])>0:return t[::-1]
 return t
for name,attrs,idx in glb(prev,lambda n:n in (paths,grass)):
 p=attrs['POSITION'];v=local(p)
 tris=sh.polygons(v[idx,:2]);sel=sh.intersects(tris,patch)
 old[name]=sh.union_all(tris[sel])
 meshes[name]=[attrs,idx[~sel].tolist(),[]]
 for ids,poly in zip(idx[sel],tris[sel]):
  pts=v[ids]
  a=np.linalg.inv(np.c_[pts[:,:2],np.ones(3)])
  near.append((poly,a@pts[:,2]))
  for piece in sh.get_parts(sh.constrained_delaunay_triangles(poly-patch)):
   q=oriented(np.array(piece.exterior.coords[:3]))
   weights=np.c_[q,np.ones(3)]@a
   out={k:weights@vals[ids] for k,vals in attrs.items()}
   out['NORMAL']/=np.linalg.norm(out['NORMAL'],axis=1)[:,None]
   meshes[name][2].append(out)
   for xyz,pt in zip(out['POSITION'],q):
    if patch.boundary.distance(sh.Point(pt))<1e-7:edge[key(pt)]=xyz[1]+35
def previous_height(q):
 p=sh.Point(q)
 return max(np.r_[q,1]@a for poly,a in near if poly.distance(p)<.00001)
for q in list(patch.exterior.coords)[:-1]:
 if q not in edge:edge[q]=previous_height(q)
def ring(boundary,pts):
 return sorted([q for q in pts if boundary.distance(sh.Point(q))<1e-7],key=lambda q:boundary.project(sh.Point(q)))
def add(name,t):
 v=world(oriented(np.array(t)))
 normal=np.cross(v[1]-v[0],v[2]-v[0])
 assert normal[1]>0
 out={'POSITION':v,'NORMAL':np.tile(normal/np.linalg.norm(normal),(3,1))}
 if name==paths:
  out['TEXCOORD_0']=v[:,[0,2]]@np.array([[.44716322,-.329677159],[.329677159,.447163221]])
 meshes[name][2].append(out)
for l,r in zip(xs,xs[1:]):
 for b,t in zip(ds,ds[1:]):
  q=np.array([[*k,h] for k,h in controls.items() if l<=k[0]<=r and b<=k[1]<=t])
  for tile in q[Delaunay(q[:,:2]).simplices]:
   add(grass if t<=-1.8 and l>=-3.55 else paths,tile)
collar=sh.Polygon(ring(patch.boundary,edge),[ring(core.boundary,controls)])
assert collar.is_valid
for face in sh.get_parts(sh.constrained_delaunay_triangles(collar)):
 pts=[key(k) for k in face.exterior.coords[:3]]
 add(paths if old[paths].contains(face.centroid) else grass,[[*k,(controls|edge)[k]] for k in pts])
final={}
for name,(attrs,kept,new) in meshes.items():
 fields={k:np.vstack([a]+[tris[k] for tris in new]).astype('f') for k,a in attrs.items()}
 ix=np.vstack((kept,np.arange(len(attrs['POSITION']),len(fields['POSITION'])).reshape(-1,3)))
 xyz=fields['POSITION'][ix]
 good=np.linalg.norm(np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0]),axis=1)>1e-10
 assert good[:len(kept)].all()
 used,remap=np.unique(ix[good].flatten(),return_inverse=True)
 print(name,'unchanged',len(kept),'new',len(new),'degenerates dropped',sum(~good))
 final[name]={k:v[used].ravel().tolist() for k,v in fields.items()}|{'indices':remap.ravel().tolist()}
Path('build/ground.json').write_text(json.dumps(final))
