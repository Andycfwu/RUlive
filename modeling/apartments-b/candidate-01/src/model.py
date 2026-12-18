"""Build the standalone model from the packed, read-only Phase 3A Blender library."""

import json
import sys
from hashlib import sha256

import bpy

from site_b import BASE, P3, WORK

PREFIX = "RUL_B"
OLD = P3 / "assets/RuLive-Livingston.blend"
baseline = "--baseline" in sys.argv
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 1.0
scene["CRS"] = "EPSG:6526 + NAVD88. Add (155235,187849,35) metres."
scene.render.engine = "CYCLES"
scene.cycles.samples = 12
scene.cycles.use_denoising = True
scene.world = bpy.data.worlds.new("RUL_B_Review")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.82, 0.89, 1.0, 1.0)
root = bpy.data.objects.new(PREFIX, None)
root["rutgers_id"] = "4178"
scene.collection.objects.link(root)
with bpy.data.libraries.load(str(OLD), link=False) as (src, dst):
    dst.objects = [
        n
        for n in src.objects
        if n.startswith(("Mass B / ", "Facade B / ")) and n != "Facade B / Passage floor"
    ]
objects = {}
for o in dst.objects:
    scene.collection.objects.link(o)
    objects[o.name] = o
    o.parent = root
    o["source_name"] = o.name
    o.name = "RUL_B_" + o.name.replace(" / ", "_").replace(" ", "_")
    o.data.name = o.name
bpy.context.view_layer.update()
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = 0.3
if not baseline:
    from detail import apply

    apply(objects, root)
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(BASE / "RUL_B.blend"), compress=True)
    from optimize import optimize

    optimize(objects)
# Restore Phase 3A's alpha/PBR representation after saving the editable Cycles nodes.
pbr = json.loads((P3 / "assets/verification.json").read_text())["building_b_glazing"]["glb"]
for name in ["B_ResidentialGlass", "B_ShopGlass"]:
    mat = bpy.data.materials[name]
    tree = mat.node_tree
    spec = tree.nodes["Principled BSDF"]
    spec.inputs["Metallic"].default_value = 0
    spec.inputs["Roughness"].default_value = pbr[name]["roughness"]
    spec.inputs["Base Color"].default_value = mat.diffuse_color[:]
    spec.inputs["Alpha"].default_value = pbr[name]["opacity"]
    tree.links.new(spec.outputs[0], tree.nodes["Material Output"].inputs[0])
bpy.context.view_layer.update()
for obj in scene.objects:
    assert obj.type in ("EMPTY", "MESH") and obj.name.startswith(PREFIX)
    obj.select_set(True)
bpy.context.view_layer.objects.active = root
result = WORK / "before.glb" if baseline else BASE / "model.glb"
bpy.ops.export_scene.gltf(
    filepath=str(result),
    export_format="GLB",
    use_selection=True,
    export_extras=True,
    export_cameras=False,
    export_lights=False,
    export_texcoords=True,
    export_normals=True,
    export_yup=True,
    export_materials="EXPORT",
    export_image_format="AUTO",
)
print("Exported", result, result.stat().st_size, sha256(result.read_bytes()).hexdigest())
