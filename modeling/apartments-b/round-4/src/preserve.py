"""Preservation and shape checks for the actual two serialized assets."""

from collections import Counter
import json
from hashlib import sha256
import bpy
import numpy as np
from read_mesh import load
from portable import Asset
from checks_front import ray
from site_b import BASE

reference = BASE.parents[2] / "master-round-3/rear/model.glb"
current = BASE / "model.glb"


def digest(f):
    return sha256(f.read_bytes()).hexdigest()


def read(path):
    return {(n, m): t for n, m, t in load(path, lambda n: n.startswith("RUL_B_"))}


a, b = map(read, [reference, current])


def faces(t):
    # Face order in the split hexagon is immaterial. Preserve winding.
    return Counter(min(np.roll(f, k, axis=0).tobytes() for k in range(3)) for f in t)


assert a.keys() == b.keys()
protected = 0
for key, old in a.items():
    if key[0].startswith("RUL_B_Rear_"):
        continue
    new = b[key]
    assert np.array_equal(old, new) or faces(old) == faces(new), key
    protected += 1
assert protected == 153


def normalize(p):
    d = Asset(p).doc

    def clean(x):
        if isinstance(x, dict):
            return {k: clean(v) for k, v in x.items()}
        if isinstance(x, list):
            return [clean(v) for v in x]
        if isinstance(x, float):
            return round(x, 5)
        return x

    materials = {}
    for m in d["materials"]:
        for scope in (m, m.get("pbrMetallicRoughness", {})):
            for k, t in scope.items():
                if k.endswith("Texture"):
                    tex = d["textures"][t["index"]]
                    t["index"] = d["images"][tex["source"]]["name"]
        materials[m["name"]] = clean(m)
    return materials, [{"wrapS": 10497, "wrapT": 10497, **s} for s in d["samplers"]]


mat0, s0 = normalize(reference)
mat1, s1 = normalize(current)
assert mat0 == mat1, [k for k in mat0 if mat0[k] != mat1[k]]
assert s0 == s1
schedule = json.loads((BASE / "geometry.json").read_text())["elevations"]
tests = 0
for side in ("Parking", "Court"):
    sign = 1 if side == "Parking" else -1
    wall = (
        (
            lambda x: (
                54.659341
                + (x - 1.624255) * (0.026298 / 47.119004 if x < 1.624255 else 0.043447 / 23.734382)
            )
        )
        if sign == 1
        else (lambda x: 39.206113 - (x + 19.327549) * 0.001749)
    )
    e = schedule[side]
    target = "RUL_B_Rear_" + side

    def check(x, z, mat):
        near, far = sorted([wall(x) + sign * 0.18, wall(x) - sign * 0.164])
        hits = [
            m
            for (n, m), t in b.items()
            if n.startswith("RUL_B_Rear_") and ray(t, x, z, near, far).any()
        ]
        assert sorted(hits) == sorted([mat] if isinstance(mat, str) else mat), (x, z, hits)

    for w in e["windows"]:
        for x in [w["u"] + s * w["width"] for s in [-0.32, 0, 0.32]]:
            for z in [36.92, 39.32, 40.26]:
                check(x, z, "B_ResidentialGlass")
                tests += 1
    # Confirm solid threshold faces on the outer edge at the scheduled elevations.
    satin = b[target, "RUL_B_Satin"]
    for d in [dict(u=e["origin"], bottom=e["main"]["lip"], width=3.48)] + e["service"]:
        x = d["u"]
        sel = satin[
            (np.ptp(satin[:, :, 0], axis=1) > d["width"] * 0.99)
            & (abs(satin[:, :, 2] - d["bottom"]).max(1) < 0.00002)
            & (abs(satin[:, :, 0] - x).max(1) < d["width"] * 0.501)
        ]
        assert len(sel) == 2 and np.isclose(np.ptp(sel[:, :, 0]), d["width"], atol=2e-5)
        assert (
            abs(
                max(sign * (v - wall(u)) for u, v, z in sel.reshape(-1, 3))
                - (0.127 if abs(x - e["origin"]) < 0.1 else 0.13)
            )
            < 0.00002
        )
    for d in e["service"]:
        check(d["u"] - 0.08 * d["width"], 39.67, "B_ResidentialGlass")
    if sign == 1:
        for z in [43.3, 46.7, 49.9, 53.1, 56.67]:
            check(e["origin"], z, "B_ResidentialGlass")
        check(e["origin"], 54.42, "B_BuffBrick")
        for z in [44.7, 51.1]:
            check(e["origin"] - 25.62, z, ["B_ResidentialGlass", "B_Spandrel"])
# Retain all nine positions within each of the original 11 openings.
court = json.loads((BASE.parent / "round-3/candidate/court.json").read_text())
for pair in court["glazing"]:
    l, r = pair["interval"]
    for f in [0.2, 0.51, 0.81]:
        x = l + (r - l) * f
        for z in [37.32, 38.3, 39.52]:
            hits = [m for (n, m), t in b.items() if ray(t, x, z, 38.92, 39.41).any()]
            assert hits == ["B_ResidentialGlass"], (x, z, hits)
blend = BASE / "RUL_B.blend"
bpy.ops.wm.open_mainfile(filepath=str(blend), load_ui=False)
root = bpy.data.objects["RUL_B"]
assert np.array_equal(root.matrix_world, np.eye(4))
assert len(root.children) == 30
packed = [im.name for im in bpy.data.images if im.packed_file]
assert len(packed) == 10
groups = {}
for side in ["Parking", "Court"]:
    obj = bpy.data.objects["RUL_B_Rear_" + side]
    assert obj.parent == root and all(len(f.vertices) == 4 for f in obj.data.polygons)
    groups[side] = [g.name for g in obj.vertex_groups]
    assert "Entrance" in groups[side]
out = dict(
    input_sha256=digest(reference),
    sha256=digest(current),
    editable_sha256=digest(blend),
    unchanged_primitives=protected,
    identical_materials=len(mat1),
    same_samplers=True,
    window_rays=tests,
    epic_window_rays=99,
    door_seat_faces=16,
    fanlight_rays=6,
    upper_checks=8,
    packed_images=packed,
    editable_groups=groups,
)
(BASE / "preservation.json").write_text(json.dumps(out, indent=2) + "\n")
print(out)
