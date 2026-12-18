"""Apply the campus audit to the Lucy Stone release and its unchanged external bridge."""
from frame import base, root, sd
import importlib.util
import json
from pathlib import Path
from tempfile import TemporaryDirectory

spec = importlib.util.spec_from_file_location('combined', root/'campus-map/tools/audit.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)
original = audit.root.resolve()
assets = base/'assets'
prior = root/'master-round-7-tillett/assets'
previous = json.loads((prior/'campus-checks.json').read_text())
with TemporaryDirectory(dir=base/'build') as directory:
    audit.root = Path(directory)
    (audit.root/'Livingston.glb').symlink_to(assets/'Livingston.glb')
    (audit.root/'Bridge-study.glb').symlink_to(original/'Bridge-study.glb')
    audit.src['RUL_TILLETT'][1]='tillett-hall/round-4/tower-fit'
    audit.run(carr_approach=True)
    now = json.loads((audit.root/'checks.json').read_text())
    assert previous.keys() == now.keys()
    assert all(k.startswith(('LSH','TILLETT','Plaza prior')) or previous[k]==v for k,v in now.items())
    assert now['BECK low seat']==[3,0,0]
    for k in ['checks.json','contacts.csv']:
        (audit.root/k).replace(assets/('campus-'+k))
import csv
def contacts(path):
    with path.open() as stream:
        return list(csv.reader(stream))[1:]
old=contacts(prior/'campus-contacts.csv')
new=contacts(assets/'campus-contacts.csv')
def local(r):
 x,y=sd([float(r[2]),float(r[3])])
 return r[0].startswith('LSH') or (r[0].startswith('TILLETT new-contacts') and -26<x<27 and -44<y<-26)
other=lambda a:[r for r in a if not local(r)]
with open(assets/'tillett.csv','w') as f:
 w=csv.writer(f);w.writerow(['control','E','N','base_H','prior_H','new_H','base_minus_grade_mm'])
 for a,b in zip(new,old):
  if local(a) and a[0].startswith('TILLETT'):
   w.writerow(a[1:5]+[b[5],a[5],a[6]])
   if 'doors' in a[0]:assert abs(float(a[6]))<4,a
   else:assert float(a[6])<0,a
# The new hardscape mesh replaces the old surface under four Tillett
# supports and some prior plaza references. Verify each height and control.
assert len(new)==len(old)
for a,b in zip(other(new),other(old)):
 assert a[:5]==b[:5] and abs(float(a[5])-float(b[5]))<.00002,(a,b)
 if a[-1]!=b[-1]:assert a[-1].startswith('Site7 / Lucy ')

for a,b in zip([r for r in old if r[1].startswith('Tillett feet')],[r for r in new if r[1].startswith('Tillett feet')]):
    assert a[:5]==b[:5] and abs(float(a[6])-float(b[6]))<.02
print(len(new),'controls',len(other(new)),'outside the approaches unchanged')
