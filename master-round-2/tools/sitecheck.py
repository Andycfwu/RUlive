"""Check area coverage and the future Dining Commons plan reference."""
from plan import *
from collections import Counter
zone_area=sum(g.area for g in zones.values())
mask=sh.union_all([sh.set_precision(g,0) for g in zones.values()])
reserved=LineString([(155282.669-155235,187849-187622.093),(155278.965-155235,187849-187624.54)])
trees=list(csv.DictReader(open('sources/canopies.csv')))
edge=min(reserved.distance(Point(float(r['E'])-155235,187849-float(r['N'])))-float(r['radius_p85']) for r in trees)
result=dict(plan_area=F.area,zone_areas={k:g.area for k,g in zones.items()},
    unclassified_m2=(F-mask).area,overlap_m2=zone_area-mask.area,
    tree_counts=Counter(r['layer'] for r in trees),bridge_reference_local=list(reserved.coords),
    nearest_candidate_canopy_margin_m=edge,bridge_meets_outline=reserved.distance(buildings[4160])<.001)
print(result)
assert edge>0 and result['bridge_meets_outline']
assert result['unclassified_m2']<.1 and abs(result['overlap_m2'])<.1
Path('assets/site.json').write_text(json.dumps(result,indent=2)+'\n')
