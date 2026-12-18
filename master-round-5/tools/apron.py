"""Clip lawn and sidewalk triangles at the proposed brick perimeter in 4160 UV.
Match each old edge crossing in XYZ. Keep both recesses separate around the fixed bay.
"""
from grounds import *
from scipy.spatial import Delaunay
brick='Paths / 4160 crossing apron'
# Outer curve returns to the walk. Short shoulders stop inside the base of each jamb.
patch=sh.Polygon([(13.14,4.55),(13.14,1.35),(13.17,1.07),(13.27,.80),
 (13.43,.56),(13.65,.37),(13.90,.23),(14.18,.14),(14.46,.11),
 (23.82,.11),(23.82,4.53),(20.73,4.53),(20.73,3.86),(20.27,3.86),
 (20.27,3.19),(15.88,2.99),(15.80,3.92),(15.76,4.55)])
meshes={};edge={};near=[]
def key(q):return tuple(np.round(q[:2],8))
def oriented(t):
 # UV has reversed handedness relative to XZ.
 if np.linalg.det(t[:2,:2]-t[2,:2])<0:return t[::-1]
 return t
for name,attrs,idx in glb(prev,lambda n:n in (paths,grass)):
 p=attrs['POSITION'];v=local(p)
 tris=sh.polygons(v[idx,:2]);sel=sh.intersects(tris,patch)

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
 if name==brick:
  out['TEXCOORD_0']=v[:,[0,2]]@np.array([[.44716322,-.329677159],[.329677159,.447163221]])
 meshes[name][2].append(out)
meshes[brick]=[{'POSITION':np.empty((0,3)),'NORMAL':np.empty((0,3)),'TEXCOORD_0':np.empty((0,2))},[],[]]
controls={key([float(r['U']),float(r['V'])]):float(r['proposed_H']) for r in table('apron')}
assert len(controls)==45
# Keep the two door jambs and their first 100 mm level too.
for r in table('stations'):
 if r['name'].startswith('crossing') and r['axis']!='center' and float(r['outward_m'])<=.1:
  controls[key([float(r['U']),float(r['V'])])]=float(r['trial_H'])
assert all(patch.contains(sh.Point(q)) for q in controls)
for q in edge: assert patch.boundary.distance(sh.Point(q))<1e-6
# Conform the triangulation to the recessed boundary, refining only missing segments.
for iteration in range(15):
 points=edge | controls
 xyz=np.array([[*q,h] for q,h in points.items()])
 faces=xyz[Delaunay(xyz[:,:2]).simplices]
 sides={frozenset((tuple(t[j,:2]),tuple(t[j-1,:2]))) for t in faces for j in range(3)}
 outline=ring(patch.boundary,edge)
 missing=[(p,q) for p,q in zip(outline,outline[1:]+outline[:1]) if frozenset((p,q)) not in sides]
 if not missing:break
 for p,q in missing:edge[key((np.array(p)+q)/2)]=(edge[p]+edge[q])/2
else:raise RuntimeError('unresolved boundary')
surface=0
for t in faces:
 poly=sh.Polygon(t[:,:2])
 # Rounding collinear rim points can create slivers outside the constrained ring.
 if poly.area>1e-9 and patch.contains(poly.centroid):
  surface+=poly.area
  add(brick,t)
assert abs(surface-patch.area)<1e-5
print('Brick area',surface,'rim',len(edge),'controls',len(controls),'refinements',iteration)
final={}
for name,(attrs,kept,new) in meshes.items():
 fields={k:np.vstack([a]+[tris[k] for tris in new]).astype('f') for k,a in attrs.items()}
 ix=np.vstack((np.asarray(kept,dtype=int).reshape(-1,3),np.arange(len(attrs['POSITION']),len(fields['POSITION'])).reshape(-1,3)))
 xyz=fields['POSITION'][ix]
 good=np.linalg.norm(np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0]),axis=1)>1e-10
 assert good[:len(kept)].all()
 used,remap=np.unique(ix[good].flatten(),return_inverse=True)
 print(name,'unchanged',len(kept),'new',len(new),'degenerates dropped',sum(~good))
 final[name]={k:v[used].ravel().tolist() for k,v in fields.items()}|{'indices':remap.ravel().tolist()}
Path('build/ground.json').write_text(json.dumps(final))
