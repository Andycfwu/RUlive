"""Apply the campus audit to the Apartments release and its unchanged external bridge."""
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
prior = root/'master-round-7-business/assets'
previous = json.loads((prior/'campus-checks.json').read_text())
with TemporaryDirectory(dir=base/'build') as directory:
    audit.root = Path(directory)
    (audit.root/'Livingston.glb').symlink_to(assets/'Livingston.glb')
    (audit.root/'Bridge-study.glb').symlink_to(original/'Bridge-study.glb')
    audit.src['RUL_TILLETT'][1]='tillett-hall/round-4/tower-fit'
    audit.run(carr_approach=True)
    now = json.loads((audit.root/'checks.json').read_text())
    assert previous.keys() == now.keys()
    assert all(k.startswith(("C street court exit","C garden court exit","A outer lip","A paving","B frontage")) or previous[k]==v for k,v in now.items())
    assert now['BECK low seat']==[3,0,0]
    for k in ['checks.json','contacts.csv']:
        (audit.root/k).replace(assets/('campus-'+k))
import csv
def contacts(path):
    with path.open() as stream:
        return list(csv.reader(stream))[1:]
old=contacts(prior/'campus-contacts.csv')
new=contacts(assets/'campus-contacts.csv')
assert len(old)==len(new)
for a,b in zip(old,new):
 if a[0] in ('C street court exit','C garden court exit'):
  assert a[:4]==b[:4] and abs(float(b[6]))<1
  continue
 assert a[:5]==b[:5] and abs(float(a[5])-float(b[5]))<.00001,(a,b)
assert now['RBS expanded'][0]==575
print('Checks compared',len(new),now['RBS expanded'])
