"""Apply the campus audit to the Carr release and its unchanged external bridge."""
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
prior = root/'master-round-7-beck/assets'
previous = json.loads((prior/'campus-checks.json').read_text())
with TemporaryDirectory(dir=base/'build') as directory:
    audit.root = Path(directory)
    (audit.root/'Livingston.glb').symlink_to(assets/'Livingston.glb')
    (audit.root/'Bridge-study.glb').symlink_to(original/'Bridge-study.glb')
    audit.run(carr_approach=True)
    now = json.loads((audit.root/'checks.json').read_text())
    assert previous.keys() == now.keys()
    assert {k for k in now if now[k] != previous[k]} == {'CARR baseline','Plaza prior'}
    print('Carr',now['CARR baseline'])
    assert now['BECK low seat'] == [3,0,0]
    for k in ['checks.json','contacts.csv']:
        (audit.root/k).replace(assets/('campus-'+k))
# Confirm individual contact rows as well as group extremes and sightlines.
import csv
def contacts(path):
    with path.open() as stream:
        return list(csv.reader(stream))[1:]
old = contacts(prior/'campus-contacts.csv')
new = contacts(assets/'campus-contacts.csv')
assert len(old) == len(new)
changes = [(a,b) for a,b in zip(old,new) if a != b]
assert all(b[0]=='CARR baseline' or (b[0]=='Plaza prior' and 'carr' in b[1].lower()) for a,b in changes)
changes=[(a,b) for a,b in changes if b[0]=='CARR baseline']
assert len(changes) == 5
assert all(a[:5] == b[:5] and b[0] == 'CARR baseline' and abs(float(b[6])) < .02 for a,b in changes)
print(len(new), 'campus controls checked, 5 on rebuilt Carr patch.')
