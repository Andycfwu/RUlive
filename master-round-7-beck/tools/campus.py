"""Apply the campus audit to the Beck release and its unchanged external bridge."""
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
previous = json.loads((original/'checks.json').read_text())
with TemporaryDirectory(dir=base/'build') as directory:
    audit.root = Path(directory)
    (audit.root/'Livingston.glb').symlink_to(assets/'Livingston.glb')
    (audit.root/'Bridge-study.glb').symlink_to(original/'Bridge-study.glb')
    audit.run()
    now = json.loads((audit.root/'checks.json').read_text())
    assert previous.keys() == now.keys()
    assert {k for k in now if now[k] != previous[k]} == {'BECK low seat'}
    assert now['BECK low seat'] == [3,0,0]
    for k in ['checks.json','contacts.csv']:
        (audit.root/k).replace(assets/('campus-'+k))
# Confirm individual contact rows as well as group extremes and sightlines.
import csv
def contacts(path):
    with path.open() as stream:
        return list(csv.reader(stream))[1:]
old = contacts(original/'contacts.csv')
new = contacts(assets/'campus-contacts.csv')
assert len(old) == len(new)
changes = [(a,b) for a,b in zip(old,new) if a != b]
assert len(changes) == 3
assert all(a[:5] == b[:5] and b[0] == 'BECK low seat' and float(b[6]) == 0 for a,b in changes)
print(len(new), 'campus controls checked, 3 corrected at the lower Beck opening.')
