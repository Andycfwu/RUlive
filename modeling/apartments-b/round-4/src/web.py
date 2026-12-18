"""Generate a browser asset in memory from a saved source, never saving back."""

import json

from hashlib import sha256

import bpy

from portable import prepare
from site_b import BASE, P3, WORK


PREFIX = "RUL_B"
source = BASE / "RUL_B.blend"
bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False)
scene = bpy.context.scene
root = scene.objects[PREFIX]
objects = {o["source_name"]: o for o in scene.objects if "source_name" in o}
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
result = BASE / "model.glb"
bpy.ops.export_scene.gltf(
    filepath=str(WORK / "web-raw.glb"),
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
raw = WORK / "web-raw.glb"
packed = WORK / "packed.glb"
# This exporter omits the RGB multiply from the Blender material.
# Carry the authored tint into glTF alongside the shared stone textures.
from portable import Asset

asset = Asset(raw)
ashlar = next(m for m in asset.doc["materials"] if m["name"] == "RUL_B_RearAshlar")
node = next(n for n in bpy.data.materials["RUL_B_RearAshlar"].node_tree.nodes if n.type == "MIX_RGB")
ashlar["pbrMetallicRoughness"]["baseColorFactor"] = [
    round(v, 6) for v in node.inputs[2].default_value
]
raw.write_bytes(asset.pack())
packed.write_bytes(prepare(raw))
packed.replace(result)
print("Exported", result, result.stat().st_size, sha256(result.read_bytes()).hexdigest())
