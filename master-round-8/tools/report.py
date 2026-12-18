"""Build an offline photo and zone review. All images stay at their source paths."""
from site8 import *
from collections import Counter
from datetime import datetime
a=rows(out/'inventory.csv')
zoneset=rows(out/'zones.csv')
requests=rows(out/'requests.csv')
grade=rows(out/'grade-review.csv')
cameras={r['id'][-4:]:r for r in rows(out/'cameras.csv')}
views=json.loads((out/'zone-views.json').read_text())
scene=json.loads((out/'scene.json').read_text())
before,after=[json.loads((out/(k+'.json')).read_text()) for k in ['before','after']]
ref={
 'club':('0973','Four benches face the walk. The gaps, joint spacing, pot profiles and winter canopy still differ.'),
 'court':('0972','Look for the waste basket beside the doors, low wall, paving and trees. The wall ends and paver bond need a closer view.'),
 'banner':('0970','The banner and grate sit on the planting island. Pole and grate offsets are approximate. The tree line partly masks the sign.'),
 'c':('1020','Two square covers mark the approach to the passage. Panel spacing, offsets and the grade toward the street remain approximate.'),
 'beck':('0976','Check the planter pair and two containers on the signed side. The closer virtual camera emphasizes the entrance. Local scan registration is provisional.'),
 'henry':('0994','The round cover lies at the stair end of the umbrella row. The legacy tables are offset relative to the 2025 aerial. Resolve the trees, paving and furniture together.'),
 'east':('','The two roof planes use 9,002 inlier returns. Individual posts, module spacing and braces are inferred. Parking stripes and curb details are unresolved.'),
 'air':('','Review the additional canopy coverage against the earlier build. The distant level of detail simplifies crowns. Stem locations are inferred.'),
 'qdoba':('1003','The low wall has two short returns around the opening. Check the cover and how the low wall frames it. The photo heading conflicts with the shop orientation.'),
 'rack':('1004','Check the rack between piers. Its six loops and footprint are provisional. The older loose seating along this side needs a second check.'),
 'patio':('0958','The six tread strips and lower grate sit on the existing patio. Look for mirrored flights, two doors and a lower table court. The total rise needs measurement.')}
shots=[]
for l,r in zip(before['shots'],after['shots'],strict=True):
    assert l['name']==r['name']
    name=r['name']
    id,note=ref[name]
    _,eye,aim,angle=next(v for v in scene['views'][r['id']] if v[0]==r['label'])
    e=155235+eye[0];n=187849-eye[2]
    yaw=math.degrees(math.atan2(aim[0]-eye[0],eye[2]-aim[2]))%360
    position=f"Model E {e:.1f} / N {n:.1f} · {yaw:.0f}° grid · {angle}° vertical FOV"
    if id:
        c=cameras[id]
        dist=math.hypot(float(c['E'])-e,float(c['N'])-n)
        position+=f"   •   Phone fix {dist:.1f} m away · {float(c['true_heading']):.0f}° recorded"
        assert (root/f'master-round-6/field-2026-12-17/thumbs/IMG_{id}.jpg').exists()
    shots.append(dict(**r,old=l,ref=id,note=note,position=position))
    for suffix in ['before','after']:assert (base/f'previews/{name}-{suffix}.jpg').exists()
def cat(t):
    for label,regex in [
        ('Walls and barriers','wall|barrier'),
        ('Outdoor seating','chair|bench|table|umbrella'),
        ('Landscaping','tree|trunk|shrub|evergreen|pine|mulch|plant|hedge|pot|grass|canopy estimate'),
        ('Lighting','light|lamp|lantern'),
        ('Signs and wayfinding','sign|direction'),
        ('Racks, bins and bollards','rack|cycle|basket|bin|trash|bollard|container'),
        ('Fences, gates and rails','rail|fence|gate'),
        ('Steps, ramps and curbs','tread|curb|ramp|stair|step'),
        ('Drains and covers','drain|grate|cover|lid'),
        ('Utilities and equipment','hydrant|post|dispenser|locker|library return|box|service'),
        ('Crossings and parking','beacon|parking|markings'),
        ('Paving and transitions','joint|apron|mat'),
        ('Transit','bus|transit'),
        ('Landmarks','sculpture|pedestal|monument'),
        ('Public spaces','court|plaza')]:
        if re.search(regex,t):return label
    raise ValueError(t)
categories=['Walls and barriers','Outdoor seating','Landscaping','Lighting','Signs and wayfinding','Racks, bins and bollards','Fences, gates and rails','Steps, ramps and curbs','Drains and covers','Utilities and equipment','Crossings and parking','Paving and transitions','Transit','Landmarks','Public spaces']
for r in a:
    r['category']=cat(r['feature']) if r['presence']!='unknown' else 'Field checks'
matrix=[]
for z in zoneset:
    code=z['zone']
    assert (base/f'previews/z{code}.jpg').exists()
    for k in categories:
        items=[r for r in a if r['category']==k and r['zone']==code]
        m=Counter(r['presence'] for r in items)
        matrix.append(dict(zone=code,category=k,verified_presence=m['verified'],inferred=m['inferred'],status='partial inventory' if items else 'no item record, check continuous geometry and evidence',field_check='LIV-'+code))
write('coverage.csv',matrix)
polys=[]
for p in sv.polys.values():
    clip=p.intersection(sh.box(154945,187315,155605,187975))
    for c in sh.get_parts(clip):
        if c.area>1:polys.append(' '.join(f'{x-154945:.1f},{187975-y:.1f}' for x,y in c.simplify(.48).exterior.coords))
def perf(d):
    return dict(load=d['loadMs'],calls=int(np.median([v['calls'] for v in d['shots']])),tris=int(np.median([v['triangles'] for v in d['shots']])))
hotspots=[r for r in rows(out/'ground-screen.csv') if r['review']=='persistent difference']
for r in hotspots:r['delta_mm']=round(1000*(float(r['model_H'])-float(r['median'])))
write('priority-ground.csv',hotspots)
bundle=dict(hotspots=hotspots,shots=shots,zones=zoneset,points=a,polys=polys,req=requests,grade=grade,stats=[perf(before),perf(after)],categories=categories)
template=(base/'tools/review.html').read_text()
(base/'previews/index.html').write_text(template.replace('/*DATA*/',json.dumps(bundle,ensure_ascii=False).replace('</','<\\/')))
print(bundle['stats'])
print('physical grade screen',sum(int(z['over_25cm']) for z in zoneset))
print('matches',len(a),len(matrix))
