"""Round 4. Keep the packed authored surfaces and apply the photo revision to editable quads."""

import json
from hashlib import sha256
import bpy
import bmesh
import numpy as np
from site_b import BASE, WORK, street, xyz
from finishes import material
from geometry import register

source = BASE.parent / "round-3/candidate/RUL_B.blend"
assert (
    sha256(source.read_bytes()).hexdigest()
    == "63434094a9f493580582ddc2f699041a902bd2439703b29d3e23b0f08e77b6c0"
)
bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False)
bpy.context.preferences.filepaths.save_version = 0
objects = bpy.data.objects
root = objects["RUL_B"]
bpy.data.objects.remove(objects["RUL_B_Facade_B_Recess"], do_unlink=True)
material("Terra", "b57b65", 0.76)
stone = bpy.data.materials["RUL_B_EntryStone"].copy()
stone.name = "RUL_B_RearAshlar"
nodes = stone.node_tree.nodes
link = stone.node_tree.links.new
base = nodes["Principled BSDF"].inputs["Base Color"]
mix = nodes.new("ShaderNodeMixRGB")
mix.blend_type = "MULTIPLY"
mix.inputs[0].default_value = 1
mix.inputs[2].default_value = (0.4, 0.785, 0.995, 1)
mix.location = (-445, 235)
link(base.links[0].from_socket, mix.inputs[1])
link(mix.outputs[0], base)


def trim(key):
    o = objects["RUL_B_" + key]
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.verts.index_update()
    coords = street([o.matrix_world @ v.co for v in bm.verts])
    u, v, h = coords.T
    park = (v > 54.1) & (v < 54.85)
    patch = (u > -23.3) & (u < -17.9) & (v > 38.8) & (v < 39.8) & (h > 42.15) & (h < 44.2)
    wall_a = (h < 40.7) & (abs(v - 6.1) < 0.001) & (u >= -23.501) & (u <= -14.699)
    wall_b = (h < 40.7) & (v > 9.75) & (v < 9.8) & (u >= -23.161) & (u <= -14.015)
    court = key == "Court_Glazing"
    if court:
        uv = bm.loops.layers.uv.verify()
        o.data.materials.append(stone)
    remove = []
    for f in bm.faces:
        ids = [p.index for p in f.verts]
        mat = o.data.materials[f.material_index].name
        if court:
            if mat != "Chalk":
                continue
            if u[ids].max() <= -2.2899:
                remove.append(f)
            else:
                f.material_index = len(o.data.materials) - 1
                for l in f.loops:
                    k = l.vert.index
                    l[uv].uv = ((u[k] + 19.3) / 2.44, (h[k] - 35.24) / 2.44)
        elif key == "Mass_B_Joyce_Kilmer":
            if mat == "Chalk" and (wall_a[ids].all() or wall_b[ids].all()):
                remove.append(f)
            # The street-end panel is a six-vertex polygon, split at the 40.69 head.
            if mat == "Chalk" and len(ids) == 6 and wall_a[ids].sum() == 4:
                assert np.allclose(v[ids], 6.1, atol=0.0001)
                retain = [p for p in f.verts if h[p.index] > 40.68]
                assert len(retain) == 4
                upper = (retain, f.material_index)
                remove.append(f)
        elif park[ids].all() or (mat != "B_BuffBrick" and patch[ids].all()):
            remove.append(f)
    print(key, len(remove))
    assert len(remove)
    if key == "Mass_B_Joyce_Kilmer":
        assert len(remove) == 2
        bm.faces.new(upper[0]).material_index = upper[1]
    bmesh.ops.delete(bm, geom=remove, context="FACES")
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()


for key in ("Court_Glazing", "Mass_B_Joyce_Kilmer", "Mass_B_Upper_wings", "Facade_B_Window_groups"):
    trim(key)

for key, batches in json.loads((WORK / "quads.json").read_text()).items():
    mesh = bpy.data.meshes.new("RUL_B_Rear_" + key)
    pts = []
    slots = []
    for index, (mat, quads) in enumerate(batches.items()):
        mesh.materials.append(bpy.data.materials[mat])
        pts.extend(quads)
        slots.extend([index] * len(quads))
    raw = np.array(pts).reshape(-1, 5)
    coords = xyz(raw[:, :3])
    center = (coords.max(0) + coords.min(0)) * 0.5
    mesh.from_pydata((coords - center).tolist(), [], np.arange(len(raw)).reshape(-1, 4).tolist())
    mesh.polygons.foreach_set("material_index", np.array(slots, dtype="i"))
    uv = mesh.uv_layers.new(name="RearFinish")
    uv.data.foreach_set("uv", raw[:, 3:].astype("f").ravel())
    assert not mesh.validate()
    mesh.update()
    o = objects.new(mesh.name, mesh)
    o.location = center
    bpy.context.scene.collection.objects.link(o)
    register(o, "Rear_" + key, root, False)
    o["evidence"] = "R4 photo estimate. See HANDOFF.md"
    # Named selections for the canopies, openings, covered link and stack.
    u, v, z = raw[:, :3].T
    sched = json.loads((BASE / "geometry.json").read_text())["elevations"][key]
    delta = abs(u - sched["origin"])
    masks = {
        "Canopy": (delta < 3.5)
        & (z >= sched["main"]["head"])
        & (z <= sched["main"]["top"])
        & (v > 35),
        "Entrance": (delta <= 1.76) & (z <= sched["main"]["head"]) & (v > 35),
        "Glass stack": (delta <= 3.01) & (z >= 42.19) & (v > 35),
    }
    if key == "Court":
        masks["Cinema link"] = v < 11
    for i, door in enumerate(sched["service"]):
        masks["Solid %02d" % (i + 1)] = (abs(u - door["u"]) <= door["width"] / 2 + 0.002) & (z < 37.6)
    for name, mask in masks.items():
        ids = np.flatnonzero(np.repeat(mask.reshape(-1, 4).all(1), 4)).tolist()
        assert ids, name
        o.vertex_groups.new(name=name).add(ids, 1, "REPLACE")
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(BASE / "RUL_B.blend"), compress=True)
