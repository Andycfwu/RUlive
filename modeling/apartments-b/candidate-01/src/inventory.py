"""Open the packed source and generate precise, read-only replacement inventories."""

import csv
import json
import struct
from collections import Counter

import bpy

from site_b import BASE, P3


def inventory(path):
    with path.open("rb") as f:
        size = struct.unpack("<I", f.read(16)[12:])[0]
        f.read(4)
        d = json.loads(f.read(size))
    names = {}
    totals = Counter()
    for node in d["nodes"]:
        if node.get("extras", {}).get("layer") not in ("Mass B", "Facade B"):
            continue
        mesh = d["meshes"][node["mesh"]]
        counts = Counter()
        for p in mesh["primitives"]:
            mat = d["materials"][p["material"]]["name"]
            counts[mat] += d["accessors"][p["indices"]]["count"] // 3
        totals.update(counts)
        names[node["name"]] = (sum(counts.values()), " | ".join(sorted(counts)))
    return names, totals


old, old_mats = inventory(P3 / "assets/Livingston-Plaza.glb")
new, new_mats = inventory(BASE / "model.glb")
assert {m for m in new_mats if not m.startswith("RUL_B_")} <= set(old_mats)
assert len(old) == 27 and len(new) == 28
bpy.ops.wm.open_mainfile(filepath=str(BASE / "RUL_B.blend"), load_ui=False)
scene = bpy.context.scene
root = scene.objects["RUL_B"]
assert root.parent is None and root.matrix_world.is_identity
assert not bpy.data.libraries and scene.unit_settings.scale_length == 1
assert {o.name for o in scene.objects} == set(new) | {"RUL_B"}
assert all(o.type == "MESH" and o.parent == root for o in scene.objects if o != root)
images = [im for im in bpy.data.images if im.source == "FILE" and im.users > 0]
assert images and all(im.packed_file for im in images)
for mat in ["B_ShopGlass", "B_ResidentialGlass"]:
    assert "Fresnel" in bpy.data.materials[mat].node_tree.nodes
with (BASE / "replacement.csv").open("w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["action", "object", "triangles", "materials"])
    for name in sorted(old):
        w.writerow(
            ["retain shared" if name == "Facade B / Passage floor" else "replace", name, *old[name]]
        )
    for name in sorted(new):
        w.writerow(["add under RUL_B", name, *new[name]])
with (BASE / "materials.csv").open("w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["material", "phase_3a_B_triangles_including_paving", "RUL_B_triangles", "action"])
    for name in sorted(set(old_mats) | set(new_mats)):
        role = "retain name" if name in old_mats else "new"
        if not new_mats[name]:
            role = "outside replacement"
        w.writerow([name, old_mats[name], new_mats[name], role])
print(
    "Verified",
    len(new),
    "meshes and",
    len(images),
    "packed image assets. Old",
    len(old_mats),
    "materials, current",
    len(new_mats),
)
