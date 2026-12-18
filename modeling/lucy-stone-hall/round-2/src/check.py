"""Reopen actual serialized triangles in survey metres. Rays are visibility tests only."""
from plan import *
from readglb import decode
import overlap,hashlib
file=R/'model.glb'
doc,b=decode(file)
assert all(i['name'].startswith('RUL_LSH_') for k in ['materials','meshes','images'] for i in doc[k])
assert 'cameras' not in doc and not any('uri' in i for k in ['buffers','images'] for i in doc[k])
t=np.vstack(list(b.values()))
names=np.concatenate([[k]*len(d) for k,d in b.items()])
f=R.parent.parent/'business-school/round-2/model.glb'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
assert sha(f)=='bc43e2848f71387cfade0687a0bf364322557ee750a0c611ae3630da30bc8c43'
a=t[:,0];d=t[:,1]-a;e=t[:,2]-a
def ray(start,end,omit=()):
 start=np.array(start);u=np.array(end)-start
 cross=np.cross(u,e);det=(d*cross).sum(1)
 ix=np.flatnonzero(abs(det)>1e-8)
 s=start-a[ix];v=np.cross(s,d[ix])
 al=(s*cross[ix]).sum(1)/det[ix];be=v@u/det[ix];dist=(e[ix]*v).sum(1)/det[ix]
 valid=(al>=-1e-6)&(be>=-1e-6)&(al+be<=1.000001)&(dist>1e-6)&(dist<=1)
 for j in np.argsort(np.where(valid,dist,np.inf)):
  if not valid[j]:break
  if names[ix[j]] in omit:continue
  return names[ix[j]],round(float(dist[j]*np.linalg.norm(u)),4)
 return 'clear',''
def highest(t,q):
    h=np.full(len(q),np.nan)
    a=t[:,0];b=t[:,1]-a;c=t[:,2]-a
    det=b[:,0]*c[:,1]-c[:,0]*b[:,1]
    sel=(abs(det)>1e-8)&(np.max(t[:,:,2],axis=1)>0.0)
    for k in np.nonzero(sel)[0]:
        lo=t[k].min(axis=0);hi=t[k].max(axis=0)
        ix=np.nonzero((q[:,0]>=lo[0]-1e-6)&(q[:,0]<=hi[0]+1e-6)&(q[:,1]>=lo[1]-1e-6)&(q[:,1]<=hi[1]+1e-6))[0]
        if not len(ix):continue
        x,y=(q[ix,:2]-a[k,:2]).T
        u=(x*c[k,1]-y*c[k,0])/det[k];v=(y*b[k,0]-x*b[k,1])/det[k]
        keep=(u>=-1e-6)&(v>=-1e-6)&(u+v<=1.000001)
        h[ix[keep]]=np.fmax(h[ix[keep]],(a[k,2]+b[k,2]*u+c[k,2]*v)[keep])
    return h
def assess():
 p=np.vstack([d for k,d in b.items() if k in [patch[n]+'_'+n for n in zones]])
 area=sh.union_all(sh.polygons(p[:,:,:2]))
 anchors=[];edges=[]
 for i,pt in enumerate(v):
  x=p.reshape(-1,3);x=x[np.argmin(np.linalg.norm(x[:,:2]-pt,axis=1))]
  anchors.append([i,*np.round(pt+origin,6),*np.round(x[:2]+origin,6),*np.round(x[:2]-pt,7),round(np.linalg.norm(x[:2]-pt),7)])
  line=sh.LineString([pt,v[(i+1)%134]])
  levels=owner(i)
  tr=b[patch[levels]+'_'+levels][:,:,:2]
  side=sh.union_all(sh.polygons(tr)).boundary
  # Use complete triangle-edge coverage, including straight split vertices.
  err=max(sh.distance(sh.line_interpolate_point(line,np.linspace(0,1,21),normalized=True),side))
  edges.append([i,levels,patch[levels],round(length[i],6),round(err,7)])
 table('anchors.csv','vertex E N mesh_E mesh_N dE dN delta_m',anchors)
 table('edges.csv','face zone patch length max_offset_m',edges)
 print('anchor',anchors[94],anchors[131],'max',max(a[-1] for a in anchors),'edge',max(x[-1] for x in edges),'area',area.area,ring.area,area.symmetric_difference(ring).area)
 out=[];cells_out=[]
 for i in range(1,20):
  k=f'R{i:02}';a=q[ids==k]
  ix=np.vstack([d for n,d in b.items() if n.startswith(k+'_') and 'Risers' not in n])
  h=highest(t[t[:,:,2].max(1)>=40.1],a);j=highest(ix,a)
  for s,z in [('highest',h),('piece',j)]:
   diff=z-a[:,2];hit=np.isfinite(diff)
   out.append([k,s,level[k],len(a),int(hit.sum()),int((~hit).sum()),int((abs(diff)<=.2).sum()),int((abs(diff)>.2).sum()),*np.round(np.nanpercentile(diff,[10,50,90]),4),round(np.nanmax(abs(diff)),4)])
  for p,x,y in zip(a,h,j):cells_out.append([k,*np.round(p[:2]+origin,3),p[2],round(x,4),round(y,4)])
 table('roof.csv','patch surface H cells hits misses within20cm outside20cm residual10 residual50 residual90 absmax',out)
 table('roof-probes.csv','patch E N observed highest intended',cells_out)
 tests=[]
 for k,i,s in [('Signed',109,49.5),('Loop',20,8.3),('Left',109,5.4),('Flank',109,29),('Right',105,1.96),('LightReturn',103,68),('Link',91,4.5),('Towers',130,9.3),('East',35,3.1),('Quads',93,12.5),('Elbow',52,6)]:
  depth={'Right':14,'LightReturn':23,'Link':4.65,'Towers':29,'Quads':25}.get(k,18.04)
  for off in [-.55,0,.55]:
   for z in [37.18,38.39,39.58,41.28]:
    for rev in [0,1]:
     p=point(i,s+off,1.95);r=point(i,s+off,-depth-1.95)
     if rev:p,r=r,p
     tests.append([k,off,z,rev,*np.round(p+origin,4),*np.round(r+origin,4),*ray([*p,z],[*r,z])])
 for name,p,r in [('Brick approach',[489,477.5],[524,483.55]),('Light approach',[481,468],[511,452.5])]:
  for z in [38.39,41.25,45.55]:
   tests.append([name,0,z,0,*(np.array(p)+origin),*(np.array(r)+origin),*ray([*p,z],[*r,z])])
 table('rays.csv','section offset H reverse E0 N0 E1 N1 first range',tests)
 for x in tests:
  if x[1]==0 and x[2]==38.39:print(x[0],x[3],x[-2:])
 # Test each control against exported collars, toes and sill sections.
 ct=[]
 for row in rows(R/'contacts.csv'):
  k=row['id'];pt=np.array([float(row['E']),float(row['N'])])-origin;z=float(row['H'])
  if k.startswith('P'):
   tri=b[k].reshape(-1,3);dist=project(int(k[1:4]),tri[:,:2]);center=(dist.min(0)+dist.max(0))*.5
   error=np.linalg.norm(point(int(k[1:4]),*center)-pt)
   ct.append([k,round(error,6),round(tri[:,2].min()-z,5),round(tri[:,2].max()-S,5),*ray([*pt,38],[*pt,42])])
  else:
   # Is the labeled point on an actual member? 3D segment distance to the exported metal/brick boundaries.
   pt=np.r_[pt,z];q0=t.reshape(-1,3);q1=np.roll(t,-1,axis=1).reshape(-1,3)
   diff=q1-q0;u=np.clip(((pt-q0)*diff).sum(1)/np.maximum(1e-14,(diff*diff).sum(1)),0,1)
   dist=np.linalg.norm(pt-q0-u[:,None]*diff,axis=1)
   ct.append([k,round(float(dist.min()),6),'','',names[dist.argmin()//3],''])
 table('control-check.csv','id center_or_edge_distance embed head_delta piece ray_distance',ct)
 overlap_result=overlap.broad(*overlap.load(file,sha(file)))
 (R/'overlaps.json').write_text(json.dumps(overlap_result,indent=2)+'\n')
 report=dict(identity='RUL_LSH',bytes=file.stat().st_size,triangles=len(t),children=len(b),materials=len(doc['materials']),primitives=sum(len(m['primitives']) for m in doc['meshes']),sha256=sha(file),blend=sha(R/'RUL_LSH.blend'),unchanged4181=sha(f),max_anchor=max(x[-1] for x in anchors),max_edge=max(x[-1] for x in edges),symmetric_difference_m2=area.symmetric_difference(ring).area,broad_overlaps=len(overlap_result),degenerate=int((np.linalg.norm(np.cross(d,e),axis=1)<1e-9).sum()))
 print(report)
 (R/'checks.json').write_text(json.dumps(report,indent=2)+'\n')
 assert len(b)>30 and report['max_edge']<.001 and not overlap_result
if __name__=='__main__':assess()
