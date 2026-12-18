"""Compare oriented B triangles from each assembled file, ignoring triangle order."""
from collections import Counter
from read_mesh import load, np, json, Path

def geometry(path):
    result = {}
    for name, material, tris in load(path, lambda name: name.startswith("RUL_B_")):
        result.setdefault((name, material), []).append(tris)
    return {key: np.concatenate(parts) for key, parts in result.items()}

def oriented(triangles):
    return Counter(min(np.roll(t, k, axis=0).tobytes() for k in range(3)) for t in triangles)

old = geometry("../master-round-3/assets/RuLive-Master.glb")
new = geometry("assets/RuLive-Master.glb")
assert old.keys() == new.keys()
changed = set()
protected = 0
for key, tris in old.items():
    name, material = key
    if not np.array_equal(tris, new[key]) and oriented(tris) != oriented(new[key]):
        changed.add(name)
    if not name.startswith('RUL_B_Rear_'):
        protected += 1
assert changed == {"RUL_B_Rear_Parking", "RUL_B_Rear_Court"}, changed
out = dict(changedMeshes=sorted(changed), unchangedOutsideRear=protected,
           oldTriangles=sum(map(len, old.values())), newTriangles=sum(map(len, new.values())))
print(out)
Path("assets/triangles.json").write_text(json.dumps(out,indent=2)+"\n")
