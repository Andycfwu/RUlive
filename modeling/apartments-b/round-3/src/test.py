"""Run the approved checks on a separate export. Never write to the parent delivery."""

import contextlib
import io
import json
import runpy
from collections import Counter

import bpy
import numpy as np
from fit import intervals
from research import M, R, digest, inside, outside, work
from shapely import Polygon

import frames
import site_b
from checks_front import facing, ray
from portable import Asset, uses_uv
from site_b import BASE

dest = R / "candidate"
# The approved audit recomputes both UV derivatives and tangent signs.
# Propagate its results only if every normal-mapped array is byte identical.
prior = frames.verify()


def verify():
    old, new = [Asset(x / "model.glb") for x in [BASE, dest]]
    for k in ["materials", "samplers", "textures"]:
        assert all(rec in new.doc[k] for rec in old.doc[k])

    def images(a):
        return {im["name"]: a.blocks[im["bufferView"]] for im in a.doc["images"]}

    assert images(old) == images(new)

    def arrays(a):
        table = {}
        for n in a.doc["nodes"]:
            if "mesh" not in n:
                continue
            for p in a.doc["meshes"][n["mesh"]]["primitives"]:
                m = a.doc["materials"][p["material"]]
                attrs = {k: a.values(i) for k, i in p["attributes"].items()}
                assert ("TEXCOORD_0" in attrs) == uses_uv(m)
                assert ("TANGENT" in attrs) == ("normalTexture" in m)
                key = (n["name"], m["name"])
                assert key not in table
                table[key] = dict(attrs, indices=a.values(p["indices"]))
        return table

    A, B = arrays(old), arrays(new)
    assert set(A) < set(B) and {k[0] for k in B.keys() - A.keys()} == {"RUL_B_Court_Glazing"}
    for n in old.doc["nodes"]:
        (other,) = [o for o in new.doc["nodes"] if o["name"] == n["name"]]
        for key in ["translation", "rotation", "scale", "matrix", "extras"]:
            assert n.get(key) == other.get(key)
    for k, x in A.items():
        y = B[k]
        if k == ("RUL_B_Mass_B_Upper_wings", "Chalk"):

            def faces(p):
                idx = p["indices"].reshape(-1, 3)
                return Counter(row.tobytes() for row in p["POSITION"][idx])

            assert not (faces(y) - faces(x)) and sum((faces(x) - faces(y)).values()) == 2
            continue
        assert x.keys() == y.keys() and all(np.array_equal(v, y[j]) for j, v in x.items()), k
    assert sum("TANGENT" in p for p in B.values()) == len(prior["normal_mapped"]) == 10
    return dict(
        reference=digest(BASE / "model.glb"),
        unchanged_primitives=len(A) - 1,
        normal_mapped=prior["normal_mapped"],
        identical_images=len(images(old)),
    )


site_b.BASE = dest
site_b.WORK = work
site_b.OUT = R / "views"
frames.verify = verify
with contextlib.redirect_stdout(io.StringIO()):
    checks = runpy.run_path(str(BASE / "src/check.py"), run_name="__main__")
t = checks["triangles"]
import thresholds

thresholds.MASTER = BASE.parents[1] / "master"
thresholds.SITE = M / "assets/RuLive-Master.glb"
thresholds.old = BASE / "candidate-01/model.glb"
thresholds.report()


def hits(u, z, v, far):
    return [m for (name, m), tri in t.items() if ray(tri, u, z, v - 0.05, v + far).any()]


for u, v in [(-19.33, inside(-19.33)), (-18.84, outside(-18.84))]:
    assert hits(u, 37, v, 0.05) == ["Chalk"], hits(u, 37, v, 0.05)
name = "RUL_B_Court_Glazing"
glass = t[name, "B_ResidentialGlass"]
assert len(glass) == 22 and min(facing(glass)) > 0.999
terrain = np.array(json.loads((work / "terrain.json").read_text())).reshape(-1, 3, 3)
near = terrain[(terrain[:, :, 1].min(1) < 39.3) & (terrain[:, :, 1].max(1) > 38.7)]
tiles = [
    (Polygon(ti[:, :2]), thresholds.plane(ti)) for ti in near if Polygon(ti[:, :2]).area > 1.0e-8
]
rows = []
for a, b in intervals:
    for dx in [0.2, 0.51, 0.81]:
        x = a + (b - a) * dx
        for h in [37.32, 38.3, 39.52]:
            assert hits(x, h, inside(x), 0.2) == ["B_ResidentialGlass"], (
                x,
                h,
                hits(x, h, inside(x), 0.2),
            )
    footprint = Polygon([(x, inside(x) - d) for x, d in [(a, 0.05), (b, 0.05), (b, 0.35), (a, 0.35)]])
    all_z = []
    for tile, plane in tiles:
        cut = tile.intersection(footprint)
        if cut.area > 1.0e-10:
            all_z.extend([float(plane @ [x, y, 1]) for x, y in cut.exterior.coords])
    cap = t[name, "B_Cap"]
    height = float(cap[(cap[:, :, 0].mean(1) > a) & (cap[:, :, 0].mean(1) < b), :, 2].min())
    assert height > max(all_z)
    rows.append(
        dict(interval=[a, b], strip_high_m=max(all_z), cap_low_m=height, margin_m=height - max(all_z))
    )
bpy.ops.wm.open_mainfile(filepath=str(dest / "RUL_B.blend"), load_ui=False)
root = bpy.data.objects["RUL_B"]
assert np.array_equal(root.matrix_world, np.eye(4)) and bpy.data.objects[name].parent == root
assert len([o for o in bpy.context.scene.objects if o.type == "MESH"]) == len(checks["nodes"]) - 1
packed = [i.name for i in bpy.data.images if i.packed_file]
assert len(packed) == 10
result = dict(
    sha256=digest(dest / "model.glb"),
    blend_sha256=digest(dest / "RUL_B.blend"),
    packed=packed,
    unchanged_leads_U=[-18.84, -19.33],
    rays=9 * len(rows),
    glazing=rows,
)
(dest / "court.json").write_text(json.dumps(result, indent=2) + "\n")
print("Passed", result["rays"], min(r["margin_m"] for r in rows))
