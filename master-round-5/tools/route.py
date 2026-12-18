"""Independent checks in the final GLB, using the 4160 street frame."""
from street_frame import *
import re
file=Path('assets/RuLive-Master.glb')
floor={};props={};building=[];vertices=[]
for name,a,idx in glb(file,lambda n:n.startswith(('RUL_LSC_','Furniture / 4160 ')) or n in (grass,paths)):
 p=a['POSITION'];v=local(p)
 if name in (grass,paths):floor[name]=v[idx]
 elif name.startswith('Furniture'):props.setdefault(name,[]).append(v)
 else:
  building.append(v[idx])
  vertices.append(p[:,[0,2]]*[1,-1]+[155235,187849])
results={};xy=np.vstack(vertices)
anchors={}
for i,e,n in re.findall(r'^(\d+) \[\s*([\d.]+)\s+([\d.]+)\s*\].* offset ',(src/'checks.txt').read_text(),re.M):
 anchors[i]=np.linalg.norm(xy-[float(e),float(n)],axis=1).min()
assert len(anchors)==6 and max(anchors.values())<.0001
results['anchor_offsets_m']=anchors
roof=json.loads(Path('assets/placement.json').read_text())['LSC']['roof_samples']
assert len(roof)==7
results['max_roof_delta_m']=max(abs(q['master_height']-q['reported_class6_median']) for q in roof)
assert results['max_roof_delta_m']<.1
corridor=sh.box(-19.40,-1.18,-1.35,1.22)
approach=sh.box(-2.24,-1.50,-.46,7)
t=np.vstack(building)
hits=(t.max(1)>[-19.40,-1.18,36.66]).all(1)&(t.min(1)<[-1.35,1.22,39.15]).all(1)
assert not hits.any(),t[hits][:1]
results['tested_clear_box_m']=[18.05,2.4,2.49]
polys={k:sh.polygons(t[:,:,:2]) for k,t in floor.items()}
for name,zone in [('passage',corridor),('landing',sh.box(-6.30,-1.80,1.10,4.94)),('repair',sh.box(-8.15,-2.50,2.15,10.22))]:
 pieces={k:sh.intersection(p[sh.intersects(p,zone)],zone) for k,p in polys.items()}
 union=sh.union_all(np.concatenate(list(pieces.values())))
 gap=zone.area-union.area
 overlap=sum(sh.area(p).sum() for p in pieces.values())-union.area
 lawn=sh.area(pieces[grass]).sum()
 results[name]=dict(gap_m2=gap,overlap_m2=overlap,lawn_m2=lawn)
 print(name,results[name])
 assert gap<.0001 and overlap<.0001 and (name=='repair' or lawn<.0001)
def grade(pt):
 mask=sh.intersects(polys[paths],sh.Point(pt))
 tri=floor[paths][mask][0]
 return np.r_[pt,1]@np.linalg.solve(np.c_[tri[:,:2],np.ones(3)],tri[:,2])
items={}
for name,parts in props.items():
 v=np.vstack(parts)
 hull=sh.convex_hull(sh.multipoints(v[:,:2]))
 assert hull.disjoint(corridor) and hull.disjoint(approach),name
 base=v[v[:,2]<=v[:,2].min()+.0001]
 relative=[pt[2]-grade(pt[:2]) for pt in base]
 assert max(relative)<.0001 and min(relative)>-.045,(name,min(relative),max(relative))
 items[name]=dict(min_embed_m=-max(relative),max_embed_m=-min(relative),path_clearance_m=hull.distance(corridor))
assert len(items)==11
results['site_items']=items
Path('assets/route.json').write_text(json.dumps(results,indent=2)+'\n')
print('Clear passage, supported furniture, six anchors and seven roofs passed')
