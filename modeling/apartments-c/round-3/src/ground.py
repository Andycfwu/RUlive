"""Recheck the round two reference samples before deriving the candidate."""
from fit import *
import csv
raw=[row for row in csv.DictReader(open('../../../master-round-2/assets/grades.csv')) if row['group']=='C contact']
assert len(raw)==6568
errs=[]
for k in sorted({r['label'] for r in raw}):
 rows=[r for r in raw if r['label']==k]
 p=np.array([[float(r['x'])-65,4-float(r['z'])] for r in rows])@R
 errs.extend(abs(surface(p)-np.array([float(r['h']) for r in rows])))
print(len(errs),'maximum deviation in mm',np.max(errs)*1000)
assert np.max(errs)<.00001
