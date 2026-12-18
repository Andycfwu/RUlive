"""Inspect serialized XYZ and verify the apron has exactly one surface at every tie."""
from grounds import *
from collections import Counter
brick='Paths / 4160 crossing apron'
zone=sh.box(12.9,-.25,24,4.8)
pieces={};edges={}
for name,attrs,idx in glb(Path('assets/RuLive-Master.glb'),lambda n:n in (grass,paths,brick)):
 xyz=attrs['POSITION'][idx]
 tri=sh.polygons(local(xyz)[:,:,:2])
 use=sh.intersects(tri,zone)
 pieces[name]=sh.intersection(tri[use],zone)
 sides=Counter(tuple(sorted((tuple(t[i]),tuple(t[i-1])))) for t in xyz[use] for i in range(3))
 edges[name]={s for s,c in sides.items() if c==1}
assert len(edges[brick])>0
miss=edges[brick]-edges[paths]-edges[grass]
allparts=np.concatenate(list(pieces.values()))
union=sh.union_all(allparts)
overlap=sh.area(allparts).sum()-union.area
gap=zone.area-union.area
surface=sh.union_all(pieces[brick])
r=dict(brick_m2=surface.area,checked_m2=zone.area,gap_m2=max(0,gap),overlap_m2=max(0,overlap),boundary_edges=len(edges[brick]),unmatched_edges=len(miss))
print(r)
assert surface.geom_type=='Polygon' and not surface.interiors
assert gap<1e-6 and overlap<1e-6 and not miss
for row in table('stations'):
 if row['name'].startswith('crossing'):
  assert surface.contains(sh.Point(float(row['U']),float(row['V'])))
Path('assets/apron.json').write_text(json.dumps(r,indent=2)+'\n')
