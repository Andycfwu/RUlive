"""Metric frontage geometry in the local U, depth-outward, absolute Z frame."""

import math

import bpy
import numpy as np

from finishes import labels
from site_b import C, S, grade, xyz

BOX = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def mat(key):
    return bpy.data.materials.get("RUL_B_" + key) or bpy.data.materials[key]


def register(o, name, root, cinema):
    o.name = "RUL_B_" + name
    o.data.name = o.name
    o.parent = root
    o["layer"] = "Facade B"
    o["rutgers_id"] = "4178"
    if cinema:
        o["place"] = "Rutgers Cinema"


class Wall:
    def __init__(self, name, root, origin=-4.47, slope=-0.21 / 63.85, zero=-13.2, cinema=False):
        self.name = name
        self.root = root
        self.slope = slope
        self.origin = origin - zero * slope
        self.cinema = cinema
        self.pts = []
        self.uv = []
        self.polys = []
        self.mats = []

    def point(self, x, d, z):
        return (x, self.origin + self.slope * x - d, z)

    def ground(self, x):
        return grade(x, self.point(x, 0, 0)[1] - 0.27)

    def mesh(self, m, coords, faces, region=None):
        i = len(self.pts)
        self.pts.extend([self.point(*p) for p in coords])
        for face in faces:
            self.mats.append(m)
            self.polys.append(tuple(i + k for k in face))
            if region:
                u, v, r, t = labels[region]
                self.uv.extend([(u, v), (r, v), (r, t), (u, t)])
            elif m == "EntryStone":
                q = np.array([coords[k] for k in face])
                axis = np.argsort(-np.ptp(q, axis=0))[:2]
                h, v = sorted(axis)
                self.uv.extend([((x[h] + 0.007) / 2.44, (x[v] - 35.24) / 2.44) for x in q])
            else:
                self.uv.extend([(0, 0)] * len(face))

    def box(self, m, a, b, z, t, d, back):
        assert a < b and z < t and d > back, (m, a, b, z, t, d, back)
        self.mesh(
            m, [(x, dep, h) for h in (z, t) for x, dep in ((a, d), (b, d), (b, back), (a, back))], BOX
        )

    def plane(self, m, a, b, z, t, d, region=None):
        assert a < b and z < t, (m, a, b, z, t)
        self.mesh(m, [(a, d, z), (b, d, z), (b, d, t), (a, d, t)], [(0, 1, 2, 3)], region)

    def film(self, key, a, b, z, t, d):
        self.plane("WindowGraphics", a, b, z, t, d, key)

    def post(self, m, x, d, z, t, r, n=18):
        pts = [
            (x + r * math.cos(k * math.tau / n), d - r * math.sin(k * math.tau / n), h)
            for h in (z, t)
            for k in range(n)
        ]
        self.mesh(
            m,
            pts,
            [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
            + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)],
        )

    def commit(self):
        mesh = bpy.data.meshes.new(self.name)
        pts = xyz(self.pts)
        center = (pts.max(0) + pts.min(0)) / 2
        mesh.from_pydata((pts - center).tolist(), [], self.polys)
        mapping = {n: i for i, n in enumerate(dict.fromkeys(self.mats))}
        for name in mapping:
            mesh.materials.append(mat(name))
        mesh.polygons.foreach_set(
            "material_index", np.array([mapping[m] for m in self.mats], dtype=np.int32)
        )
        if "WindowGraphics" in mapping or "EntryStone" in mapping:
            layer = mesh.uv_layers.new(name="Finish")
            layer.data.foreach_set("uv", np.array(self.uv, dtype=np.float32).ravel())
        assert not mesh.validate()
        mesh.update()
        o = bpy.data.objects.new(self.name, mesh)
        o.location = center
        bpy.context.scene.collection.objects.link(o)
        register(o, self.name, self.root, self.cinema)
        return o


def letters(w, text, a, b, z, t, d, material):
    """Individually extruded glyph outlines on a slim rail, no rectangular light box."""
    import bmesh

    from finishes import FONTS

    font = bpy.data.fonts.load(str(FONTS / "Impact.ttf"), check_existing=True)
    data = bpy.data.curves.new("RUL_B_Type", "FONT")
    data.font = font
    data.body = text
    data.space_character = 1.046
    data.extrude = 0.064
    data.resolution_u = 3
    ob = bpy.data.objects.new("RUL_B_Letters", data)
    bpy.context.scene.collection.objects.link(ob)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.convert(target="MESH")
    ob.select_set(False)
    register(ob, "Letters_" + text, w.root, True)
    mesh = ob.data
    mesh.materials.append(mat("ShadowMetal"))
    mesh.materials.append(mat(material))
    pts = np.array([v.co[:] for v in mesh.vertices])
    xmin, ymin, _ = pts.min(0)
    sx, sy, _ = np.ptp(pts, axis=0)
    new = xyz(
        [
            w.point(a + (x - xmin) / sx * (b - a), d + h, z + (y - ymin) / sy * (t - z))
            for x, y, h in pts
        ]
    )
    center = (new.max(0) + new.min(0)) / 2
    ob.location = center
    mesh.vertices.foreach_set("co", np.array(new - center, dtype="f").ravel())
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=0.00008)
    bmesh.ops.dissolve_degenerate(bm, edges=list(bm.edges), dist=0.00005)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_area() < 1e-10], context="FACES")
    bm.normal_update()
    # Classify after welding to keep the narrow returns dark, including the
    # small facets where a glyph counter meets its outside stroke.
    for face in bm.faces:
        face.material_index = int(-S * face.normal.x - C * face.normal.y > 0.999)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
