"""Build a metric Blender model, browser asset, and matched review cameras."""

import json
import math
import os
import pickle
import sys
from pathlib import Path

import bpy
import finish_nodes
import numpy as np
from mathutils import Vector
from surfaces import SPECS

root = Path(__file__).resolve().parents[1]
assets = root / "assets"
B = root / "build"
for d in [assets, root / "renders"]:
    d.mkdir(exist_ok=True)
a = math.radians(36.4)
c, s = math.cos(a), math.sin(a)


def pos(x, y, z):
    return Vector((65 + c * x + s * y, -4 - s * x + c * y, z - 35))


def three(v):
    return [v.x, v.z, -v.y]


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene["CRS"] = "EPSG:6526 in metres. Add (155235, 187849, 35) to XYZ. Z in NAVD88."
scene["Source"] = "RuLive | Livingston Plaza | Phase 1A and 1B"
palette = {
    **finish_nodes.JOINERY,
    "Lawn": "bcc5aa",
    "Turf": "a2b98a",
    "Moss": "94a27e",
    "Joint": "b3afa7",
    "Curb": "dedbd1",
    "Plinth": "898c87",
    "Meadow": "cbd0bb",
    "Walk": "e5e1d8",
    "Road": "696f75",
    "Lot": "a5a7a6",
    "Print": "eb153f",
    "Paint": "f9f8f3",
    "Window": "5f7788",
    "Roof": "cdcac4",
    "Frame": "515f69",
    "Iron": "343c41",
    "Steel": "839199",
    "Trim": "f6f3ed",
    "Glazing": "7595a6",
    "Tower": "b08074",
    "Reveal": "585f62",
    "Chalk": "e6ded1",
    "B_BrickJoint": "a89782",
    "Stone": "c9c1b5",
    "Lobby": "9b534e",
    "Soffit": "858685",
    "Backdrop": "e0dfd9",
    "Type": "fffaf0",
    "Fabric": "cb4854",
    "Canopy": "c46667",
    "Trunk": "827d6d",
    "Foliage": "9eaf8a",
    "Leaf": "b1bd9a",
    "Shade": "899e84",
    "Grass": "9aab7b",
    "Seat": "bd9c7c",
}
materials = {}
for k, col in palette.items():
    rgb = tuple(((int(col[j : j + 2], 16) / 255 + 0.055) / 1.055) ** 2.4 for j in (0, 2, 4)) + (1.0,)
    mat = bpy.data.materials.new(k)
    mat.use_nodes = True
    mat.diffuse_color = rgb
    p = mat.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = rgb
    p.inputs["Roughness"].default_value = 0.45 if k in ("Glazing", "Window", "Steel") else 0.86
    if k == "Canopy":
        p.inputs["Transmission Weight"].default_value = 0.19
        p.inputs["Roughness"].default_value = 0.5
    finish_nodes.finish(k, mat, p)
    materials[k] = mat
finish_nodes.install(materials)
collections = {}
objects = []


def group(name, obj, model=True):
    layer = name.split(" / ")[0]
    if layer not in collections:
        col = bpy.data.collections.new(layer)
        scene.collection.children.link(col)
        collections[layer] = col
    collections[layer].objects.link(obj)
    obj["layer"] = layer
    if layer.startswith(("Mass ", "Facade ", "Footprints")):
        block = name[-1] if layer == "Footprints" else layer[-1]
        obj["rutgers_id"] = str(4177 + "ABCD".index(block))
    if layer == "Facade B" and ("Cinema" in name or name.split(" / ")[-1].isupper()):
        obj["place"] = "Rutgers Cinema"
    if model:
        objects.append(obj)


def make(name, v, f, m, model=True):
    mesh = bpy.data.meshes.new(name)
    pts = np.asarray(v, dtype=float)
    center = (pts.min(0) + pts.max(0)) / 2
    mesh.from_pydata((pts - center).tolist(), [], f)
    idx = {v: i for i, v in enumerate(dict.fromkeys(m))}
    for key in idx:
        mesh.materials.append(materials[key])
    mesh.polygons.foreach_set("material_index", np.asarray([idx[x] for x in m], dtype=np.int32))
    if mesh.validate():
        print("Cleaned", name)
    mesh.update()
    if SPECS.keys() & idx.keys():
        finish_nodes.coordinates(mesh, pts, c, s)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = center
    group(name, obj, model)
    return obj


for file in ("ground", "housing", "details"):
    src = B / (file + ".pickle")
    if file == "details" and not src.exists() and "draft" in sys.argv:
        continue
    with src.open("rb") as stream:
        for key, data in pickle.load(stream).items():
            make(key, *data)
font_path = Path(os.getenv("RULIVE_FONT", "/System/Library/Fonts/Supplemental/Arial Narrow Bold.ttf"))
font = (
    bpy.data.fonts.load(str(font_path))
    if font_path.exists()
    else bpy.data.fonts[0]
    if bpy.data.fonts
    else None
)


def sign(text, x, y, z, w, h, col):
    data = bpy.data.curves.new("Type", "FONT")
    data.body = text
    data.align_x = "CENTER"
    data.align_y = "CENTER"
    data.extrude = 0.006
    data.resolution_u = 4
    if font:
        data.font = font
    data.materials.append(materials[col])
    name = "Facade B / " + text
    obj = bpy.data.objects.new(name, data)
    group(name, obj)
    bpy.context.view_layer.update()
    points = np.array(obj.bound_box)
    mid = (points.min(0) + points.max(0)) * 0.5
    sx, sy = w / np.ptp(points[:, 0]), h / np.ptp(points[:, 1])
    obj.location = pos(x - mid[0] * sx, y, z - mid[1] * sy)
    obj.scale = (sx, sy, 1)
    obj.rotation_euler = (math.pi / 2, 0, -a - 0.00329)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.convert(target="MESH")
    obj.select_set(False)


sign("10", -8.65, -4.807, 37.89, 0.194, 0.119, "Type")
sign("RUTGERS", -9.48, -5.248, 38.46, 2.74, 0.635, "Fabric")
sign("CINEMA", -6.71, -5.258, 38.46, 2.35, 0.635, "Type")
sign("R U T G E R S", 2.15, -4.77, 37.47, 8.37, 1.24, "Type")
sign("C I N E M A", 11.57, -4.80, 37.47, 7.63, 1.24, "Type")
make(
    "Studio / Ground",
    [(-2000, -2000, -5.832), (2000, -2000, -5.832), (2000, 2000, -5.832), (-2000, 2000, -5.832)],
    [(0, 1, 2, 3)],
    ["Backdrop"],
    False,
)
world = scene.world = bpy.data.worlds.new("Overcast sky")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.84, 0.917, 1.0, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.48
sun = bpy.data.lights.new("Afternoon", "SUN")
sun.energy = 4.05
sun.angle = 0.084
sun.color = (1, 0.932, 0.836)
light = bpy.data.objects.new("Afternoon", sun)
group("Studio", light, False)
light.location = pos(89, -112, 161) - pos(0, 0, 35)
light.rotation_euler = (-light.location).to_track_quat("-Z", "Y").to_euler()
# Positions in street axes and NAVD88 metres. Last field is the 36 mm equivalent lens.
shots = {
    "Corner": ((68, -35, 45.5), (38, -3.2, 45.6), 32),
    "Street": ((62, -30, 38.28), (32, -4, 42.78), 19),
    "Patina": ((76, 29.7, 43.95), (50.5, 24.5, 43.3), 28),
    "CopperDetail": ((61, 30.1, 44.35), (50.6, 31.5, 44.4), 31),
    "Brick": ((13.6, -12.8, 47.65), (7.88, -4.6, 47.83), 41),
    "CourtWall": ((11, 26, 40), (38.8, 25.9, 42.15), 29),
    "Plaza": ((76, -209, 137), (-51, -42, 37), 35),
    "Tower": ((-78, -75, 48), (-114, -80, 48.8), 21),
    "Cinema": ((4, -25, 39.3), (-10, -5, 40), 30),
    "Shelter": ((-33, -106, 40.8), (-51, -83, 37.98), 38),
    "Garden": ((66.9, -26, 57), (68, 20, 39), 31),
    "LawnB": ((-25.8, 15.6, 53.8), (8.7, 23.1, 36.6), 24),
    "LawnC": ((160.9, 16.7, 55), (129, 24, 37.6), 24),
    "CourtB": ((15.1, 25.5, 40.4), (32.1, 21.7, 37.35), 24),
    "CourtC": ((99.54, 12.1, 40.48), (107.8, 22.4, 37.65), 22),
    "Entry": ((-1.8, -12.6, 37.4), (-8.8, -5.1, 38.05), 30),
    "Curb": ((-69, -67, 37.4), (-50, -82, 38), 36),
    "Crossing": ((-30, -52, 77), (-61, -24, 35), 46),
    "Passage": ((28, 33.7, 38.7), (80, 33.3, 39.4), 37),
    "Overview": ((99, -321, 250), (-6, -20, 42), 29.7),
    "Reverse": ((-188, 147, 228), (-39, -28, 44), 32),
    "Site": ((0, 0, 620), (0, 0, 35), 37),
}
# Top view uses the undistorted project frame.
cams = {}
views = {}
for k, (p, t, lens) in shots.items():
    cam = bpy.data.cameras.new(k)
    cam.lens = lens
    cam.clip_start = 0.16
    cam.clip_end = 2500
    obj = bpy.data.objects.new(k, cam)
    group("Cameras", obj, False)
    eye, goal = pos(*p), pos(*t)
    if k == "Site":
        eye = Vector((55, -13, 620))
        goal = Vector((55, -13, 0))
        cam.type = "ORTHO"
        cam.ortho_scale = 474
    obj.location = eye
    obj.rotation_euler = (goal - eye).to_track_quat("-Z", "Y").to_euler()
    cams[k] = obj
    views[k] = {"eye": three(eye), "target": three(goal), "lens": lens}
scene.camera = cams["Plaza"]
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.max_bounces = 3
scene.cycles.diffuse_bounces = 2
scene.cycles.glossy_bounces = 1
scene.cycles.use_denoising = True
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = 0.3
draft = "draft" in sys.argv
w = int(os.getenv("WIDTH", "920" if draft else "1800"))
scene.render.resolution_x = w
scene.render.resolution_y = int(w * 0.628)
scene.cycles.samples = int(os.getenv("SPP", "3" if draft else "10"))
for obj in objects:
    if obj["layer"] == "Footprints":
        obj.hide_render = True
        obj.display_type = "WIRE"
if "save" in sys.argv:
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    # Keep comparison geometry in the GLB, invisible in a standard model viewer.
    # RuLive explicitly raises alpha when the Rutgers overlay is selected.
    guide = materials["Print"]
    guide.surface_render_method = "BLENDED"
    alpha = guide.node_tree.nodes["Principled BSDF"].inputs["Alpha"]
    alpha.default_value = 0.0
    bpy.ops.export_scene.gltf(
        filepath=str(assets / "Livingston-Plaza.glb"),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_extras=True,
        export_cameras=False,
        export_lights=False,
        export_texcoords=True,
        export_normals=False,
        export_materials="EXPORT",
    )
    alpha.default_value = 1.0
    bpy.ops.object.select_all(action="DESELECT")
    collections["Footprints"].hide_viewport = True
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.clip_end = 2600
                space.shading.color_type = "TEXTURE"
                space.shading.show_cavity = True
                space.overlay.show_overlays = False
                space.region_3d.view_perspective = "CAMERA"
    anchors = {
        key: three(pos(*xyz))
        for key, xyz in {
            "A": (-122, -57, 60.66),
            "B": (-12, 47, 61.545),
            "C": (138, 3, 55.04),
            "D": (39, 92, 43.59),
            "Cinema": (-8.65, -5, 38.45),
            "Shelter": (-49.49, -83.19, 39.33),
        }.items()
    }
    (assets / "views.json").write_text(
        json.dumps({"shots": views, "sun": three(light.location), "anchors": anchors}, indent=2)
    )
finish_nodes.cycles_glass(materials, world)
if "save" in sys.argv:
    bpy.ops.wm.save_as_mainfile(filepath=str(assets / "RuLive-Livingston.blend"), compress=True)
for key in sys.argv[1:]:
    if key not in cams and key not in ("Ground", "Massing"):
        continue
    scene.camera = cams[{"Ground": "Site", "Massing": "Plaza"}.get(key, key)]
    for obj in objects:
        k = obj["layer"]
        obj.hide_render = k == "Footprints"
        if key in ("Ground", "Massing"):
            obj.hide_render = k not in ["Terrain", "Streets", "Paths"] and not (
                key == "Massing" and k.startswith("Mass")
            )
    output = (B if draft else root / "renders") / (key + ".png")
    scene.render.filepath = str(output)
    bpy.ops.render.render(write_still=True)
    print("Rendered", key, flush=True)
