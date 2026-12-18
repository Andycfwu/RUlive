"""Apply the campus audit to the Tillett release and its unchanged external bridge."""
from frame import base, root
import importlib.util
import json
from pathlib import Path
from tempfile import TemporaryDirectory

spec = importlib.util.spec_from_file_location('combined', root/'campus-map/tools/audit.py')
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)
original = audit.root.resolve()
assets = base/'assets'
prior = root/'master-round-7-carr/assets'
previous = json.loads((prior/'campus-checks.json').read_text())
with TemporaryDirectory(dir=base/'build') as directory:
    audit.root = Path(directory)
    (audit.root/'Livingston.glb').symlink_to(assets/'Livingston.glb')
    (audit.root/'Bridge-study.glb').symlink_to(original/'Bridge-study.glb')
    audit.src['RUL_TILLETT'][1]='tillett-hall/round-4/tower-fit'
    audit.run(carr_approach=True)
    now = json.loads((audit.root/'checks.json').read_text())
    assert previous.keys() == now.keys()
    assert all(k.startswith('TILLETT') or previous[k]==v for k,v in now.items())
    assert now['BECK low seat']==[3,0,0]
    for k in ['checks.json','contacts.csv']:
        (audit.root/k).replace(assets/('campus-'+k))
import csv
def contacts(path):
    with path.open() as stream:
        return list(csv.reader(stream))[1:]
old=contacts(prior/'campus-contacts.csv')
new=contacts(assets/'campus-contacts.csv')
other=lambda a:[r for r in a if not r[0].startswith('TILLETT') and not r[1].startswith('Tillett feet')]
assert other(new)==other(old)
for a,b in zip([r for r in old if r[1].startswith('Tillett feet')],[r for r in new if r[1].startswith('Tillett feet')]):
    assert a[:5]==b[:5] and abs(float(a[6])-float(b[6]))<.02
print(len(new),'controls',len(other(new)),'non-Tillett unchanged')
