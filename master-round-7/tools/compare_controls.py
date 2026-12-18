"""Read-only comparison with local building handoffs as they arrive."""
from test import *
from hashlib import sha256
checks.clear()
records={}
def snapshot(path):
 data=Path(path).read_bytes()
 records[path]=sha256(data).hexdigest()
 return csv.DictReader(data.decode().splitlines())
for r in snapshot('../modeling/student-center/round-6/stations.csv'):
 if r['name'].startswith('patio'):
  test(r['name']+' '+r['axis']+' '+r['outward_m'],en(r),float(r['trial_H']))
for r in snapshot('../modeling/carr-library/round-2/baseline.csv'):
 test('Carr R2 '+r['control'],en(r),float(r['R2_edge_H']))
with open('assets/incoming.csv','w') as f:
 w=csv.writer(f);w.writerow(['point','E','N','target_H','tested_H','gap_mm','change_mm','surface']);w.writerows(checks)
Path('assets/incoming.json').write_text(json.dumps(records,indent=2))
print(len(checks),[(q[0],q[5]) for q in checks if abs(q[5])>.5])
