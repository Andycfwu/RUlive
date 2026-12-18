"""Additional offline Cycles comparison. Temporary studio objects exist only in memory."""

import sys

import bpy
from mathutils import Vector

from site_b import BASE, OUT, P3, grade, xyz

before = "--baseline" in sys.argv
source = P3 / "assets/RuLive-Livingston.blend"
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
with bpy.data.libraries.load(str(source), link=False) as (src, dst):
    dst.worlds = ["Overcast sky"]
    if before:
        dst.objects = [
            n
            for n in src.objects
            if n.startswith(("Mass B / ", "Facade B / ")) and n != "Facade B / Passage floor"
        ]
scene.world = dst.worlds[0]
if not before:
    with bpy.data.libraries.load(str(BASE / "RUL_B.blend"), link=False) as (src, dst):
        dst.objects = list(src.objects)
for o in dst.objects:
    scene.collection.objects.link(o)
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 20
scene.cycles.max_bounces = 5
scene.cycles.diffuse_bounces = 3
scene.cycles.glossy_bounces = 2
scene.cycles.use_denoising = True
scene.render.threads_mode = "FIXED"
scene.render.threads = 5
scene.render.resolution_x, scene.render.resolution_y = 1480, 930
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.view_settings.exposure = 0.3
sun = bpy.data.lights.new("Temporary sun", "SUN")
sun.energy = 4.05
sun.angle = 0.084
sun.color = (1, 0.932, 0.836)
light = bpy.data.objects.new("Afternoon", sun)
scene.collection.objects.link(light)
light.location = Vector(xyz((89, -112, 161)) - xyz((0, 0, 35)))
light.rotation_euler = (-light.location).to_track_quat("-Z", "Y").to_euler()
cam = scene.camera = bpy.data.objects.new("Review", bpy.data.cameras.new("Review"))
scene.collection.objects.link(cam)
# Unsupported surrounding context is deliberately left out of the reflection.
vertices = []
faces = []
for u in [-160, *range(-54, 54), 160]:
    h = grade(max(-52, min(51, u)), -4.76)
    vertices.extend(xyz([(u, -140, h), (u, 100, h)]))
    k = len(vertices) - 4
    if k >= 0:
        faces.append((k, k + 2, k + 3, k + 1))
base = bpy.data.meshes.new("Display only")
base.from_pydata(vertices, [], faces)
mat = bpy.data.materials.new("Temporary display base")
mat.diffuse_color = (0.51, 0.476, 0.442, 1)
base.materials.append(mat)
scene.collection.objects.link(bpy.data.objects.new("Display only", base))
for view, eye, aim, lens in [
    ("Door", (-15.1, -12.2, 36.78), (-8.49, -4.65, 37.49), 33),
    ("Shops", (-18.2, -15.9, 36.69), (-34.2, -4.62, 37.5), 28),
]:
    cam.location = Vector(xyz(eye))
    cam.rotation_euler = (Vector(xyz(aim)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens
    tag = "before" if before else "after"
    scene.render.filepath = str(OUT / f"Cycles-{view}-{tag}.png")
    bpy.ops.render.render(write_still=True)
