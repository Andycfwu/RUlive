"""Create an isolated candidate from the approved file. Never save the loaded original."""

import json
import runpy

import bpy  # isort: skip
import bmesh  # isort: skip
from fit import intervals
from research import M, R, digest, inside

import site_b
from geometry import Wall
from site_b import BASE, street

dest = R / "candidate"
dest.mkdir(exist_ok=True)
bpy.context.preferences.filepaths.save_version = 0
assert digest(BASE / "RUL_B.blend") == "fcdc628145b6a935aaf9b0d02669a381737c5228bf2bd0210d421bdb896c27e6"
assert digest(BASE / "model.glb") == json.loads((M / "sources/revisions.json").read_text())["B"]
bpy.ops.wm.open_mainfile(filepath=str(BASE / "RUL_B.blend"), load_ui=False)
root = bpy.data.objects["RUL_B"]
o = bpy.data.objects["RUL_B_Mass_B_Upper_wings"]
bm = bmesh.new()
bm.from_mesh(o.data)
found = []
for f in bm.faces:
    if o.data.materials[f.material_index].name != "Chalk":
        continue
    q = street([o.matrix_world @ v.co for v in f.verts])
    if q[:, 1].min() > 39.10 and q[:, 1].max() < 39.26 and q[:, 2].min() < 31:
        found.append(f)
        assert len(q) == 4 and abs(q[:, 2].max() - 40.69) < 0.0001
        a, b = q[:, 0].min(), q[:, 0].max()
assert len(found) == 1
bmesh.ops.delete(bm, geom=found, context="FACES")
bm.to_mesh(o.data)
bm.free()
o.data.update()
# The southwest-facing wall is slightly oblique. Use the GIS line at every end.
slope = inside(1) - inside(0)
w = Wall("Court_Glazing", root, inside(0), slope, 0)
stone = "Chalk"
w.plane("Chalk", a, -2.29, 30, 40.69, 0)
w.plane(stone, -2.29, b, 30, 36.505, 0)
w.plane(stone, -2.29, b, 40.64, 40.69, 0)
last = -2.29
for i, (left, right) in enumerate(intervals):
    w.plane(stone, last, left, 36.505, 40.64, 0)
    last = right
    lo, hi = 36.505, 40.64
    # A real wall cut, four returns and shallow dark backing. No room or door inferred.
    w.mesh(
        "Reveal",
        [
            (x, d, z)
            for d in [0, -0.38]
            for x, z in [(left, lo), (right, lo), (right, hi), (left, hi)]
        ],
        [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)],
    )
    w.plane("B_Shadow", left, right, lo, hi, -0.36)
    w.plane("B_ResidentialGlass", left, right, lo, hi, -0.112)
    w.box("B_Cap", left - 0.027, right + 0.027, lo - 0.056, lo + 0.013, 0.047, -0.19)
    # The thin mullion alternates sides. Place the opaque intermediate rail
    # under a smaller upper light. Do not infer operability from the view.
    mid = left + (right - left) * (0.66 if i % 2 == 0 else 0.34)
    for x in [left + 0.03, mid, right - 0.03]:
        w.plane("B_Gasket", x - 0.039, x + 0.039, lo, hi, -0.098)
        w.box("B_Silver", x - 0.027, x + 0.027, lo, hi, -0.035, -0.15)
    for h in [lo + 0.04, 37.955, 39.015, hi - 0.035]:
        w.plane("B_Gasket", left, right, h - 0.04, h + 0.04, -0.097)
        w.box("B_Cap", left, right, h - 0.029, h + 0.029, -0.029, -0.154)
    # Dark narrow upper bands are visible on the first and central bays.
    if i in (0, 2, 5, 6):
        w.plane("B_Spandrel", left + 0.03, right - 0.03, 38.70, 38.99, -0.104)
        w.box("B_Cap", left, right, 38.665, 38.715, -0.031, -0.156)
w.plane(stone, last, b, 36.505, 40.64, 0)
w.commit()
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(dest / "RUL_B.blend"), compress=True)
# Reuse the approved portable pipeline in this process with isolated output paths.
site_b.BASE = dest
site_b.WORK = BASE / ".work/r3"
runpy.run_path(str(BASE / "src/web.py"), run_name="__main__")
