"""Ground level along Joyce Kilmer. See HANDOFF.md for reference IDs and assumptions."""

from itertools import pairwise

import bmesh
import bpy
import numpy as np

import finishes
from geometry import Wall, letters, mat
from site_b import street

DOOR = -8.65
PAIR = 1.94
H = 2.39
LEFT = -12.60
SHOP = (-51.91, -25.13)
D = 0.208
SILVER = "B_Silver"
CAP = "B_Cap"
SEAL = "B_Gasket"


def filter_faces(obj, keep):
    m = obj.data
    bm = bmesh.new()
    bm.from_mesh(m)
    to_del = []
    for f in bm.faces:
        coord = street([obj.matrix_world @ v.co for v in f.verts])
        if not keep(m.materials[f.material_index].name, coord):
            to_del.append(f)
    bmesh.ops.delete(bm, geom=to_del, context="FACES")
    bm.to_mesh(m)
    bm.free()
    m.update()
    for i in reversed(range(len(m.materials))):
        if not any(f.material_index == i for f in m.polygons):
            m.materials.pop(index=i)


def open_front(objects):
    # Remove the closed street walls below the masonry datum, leaving
    # end returns, roof triangles and all passage wall locations intact.
    def keep(m, q):
        if m != "Chalk" or q[:, 2].max() > 40.691 or q[:, 2].min() > 30.01:
            return True
        x, _y, _ = q.mean(0)
        if (
            np.ptp(q[:, 2]) > 8
            and np.ptp(q[:, 0]) < 0.001
            and q[:, 1].min() < -4.4
            and (abs(x + 45.35) < 0.001 or abs(x + 30.8) < 0.001)
        ):
            # Duplicate internal subdivision walls would cross the coffee shop doors.
            return False
        return not (
            np.ptp(q[:, 2]) > 8 and np.ptp(q[:, 0]) > 1.8 and q[:, 1].max() < -4.4 and x < 33.52
        )

    for k in ("Joyce Kilmer", "Upper wings"):
        filter_faces(objects["Mass B / " + k], keep)
    filter_faces(objects["Facade B / Cinema"], lambda m, q: m == "B_BrickJoint")
    filter_faces(objects["Facade B / Corner shops"], lambda m, q: q[:, 2].min() > 50)
    for key in ("10", "RUTGERS", "CINEMA", "R U T G E R S", "C I N E M A"):
        bpy.data.objects.remove(objects["Facade B / " + key], do_unlink=True)
    # Map the existing jambs in place, so the 8.8 m clear width is untouched.
    ob = objects["Mass B / Joyce Kilmer"]
    mesh = ob.data
    mesh.materials.append(mat("EntryStone"))
    brick = mesh.materials.find("B_BuffBrick")
    assert brick >= 0
    bm = bmesh.new()
    bm.from_mesh(mesh)
    uv = bm.loops.layers.uv.active
    walls = []
    for f in bm.faces:
        if mesh.materials[f.material_index].name != "Chalk":
            continue
        pts = street([ob.matrix_world @ v.co for v in f.verts])
        x, y, _ = pts.mean(0)
        if -24.13 < x < -13.14 and y < 6.0 and np.ptp(pts[:, 2]) > 12:
            walls.append(f)
    assert len(walls) == 7
    # K3 shows buff brick continuing above the warm entry units.
    edges = {e for f in walls for e in f.edges}
    verts = {v for e in edges for v in e.verts}
    bmesh.ops.bisect_plane(
        bm,
        geom=walls + list(edges) + list(verts),
        plane_co=(0, 0, 40.69 - 35 - ob.location.z),
        plane_no=(0, 0, 1),
        dist=0.00001,
    )
    for f in bm.faces:
        if mesh.materials[f.material_index].name != "Chalk":
            continue
        pts = street([ob.matrix_world @ v.co for v in f.verts])
        x, y, z = pts.mean(0)
        if not (-24.13 < x < -13.14 and y < 6.0 and np.ptp(pts[:, 2]) > 9):
            continue
        upper = z > 40.69
        # The horizontal bed runs level around the jamb into the recess.
        f.material_index = brick if upper else len(mesh.materials) - 1
        axis = 0 if np.ptp(pts[:, 0]) > np.ptp(pts[:, 1]) else 1
        for loop, p in zip(f.loops, pts):
            loop[uv].uv = (
                ((p[axis] - 50.64) / 3.12, (p[2] - 40.53) / 3.2)
                if upper
                else ((p[axis] + 0.007) / 2.44, (p[2] - 35.24) / 2.44)
            )
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def pair(w, x, z, cinema=False):
    """Clear opening in the curtain wall, closed leaves with push bars behind the glass."""
    metal = "B_Door" if cinema else CAP
    h = H if cinema else 2.5
    d = D + 0.038
    half = PAIR / 2
    a, b = x - half, x + half
    # Raise only the top of the buried sill and trim the six leaf bottoms.
    # Keep the head, pulls, glass, anchored jambs and 4 mm reveal fixed.
    lift = {-8.65: 0.006, -45.86: 0.011, -32.67: 0.0075}[x]
    w.box("Plinth", a - 0.04, b + 0.04, z - 0.098, z + 0.013 + lift, d + 0.083, -0.23)
    for edge in (a, b):
        w.box(SILVER, edge - 0.04, edge + 0.04, z, z + h + 0.05, d + 0.02, -0.017)
    w.box(SILVER, a, b, z + h, z + h + 0.055, d + 0.02, -0.017)
    for left, right in [(a + 0.044, x - 0.007), (x + 0.007, b - 0.044)]:
        rail = 0.174 if cinema else 0.093
        top = 0.234 if cinema else 0.134
        sill = 0.259 if cinema else 0.19
        for l, r in [(left, left + rail), (right - rail, right)]:
            w.box(metal, l, r, z + 0.017 + lift, z + h - 0.006, d + 0.015, d - 0.076)
        for lo, hi in [(0.017 + lift, sill), (h - top, h - 0.006)]:
            w.box(metal, left + rail, right - rail, z + lo, z + hi, d + 0.015, d - 0.076)
        l = left + rail
        r = right - rail
        low = z + sill
        high = z + h - top
        for i in (l, r):
            w.box(CAP, i - 0.024, i + 0.024, low, high, d + 0.023, d - 0.04)
        for i in (high, low):
            w.box(CAP, l, r, i - 0.021, i + 0.021, d + 0.024, d - 0.04)
        # Only one transparent surface per lite. The gasket is open in the middle.
        w.plane("B_ShopGlass", l, r, low, high, d - 0.021)
        w.box(SILVER, l, r, z + 0.87, z + 0.918, d - 0.095, d - 0.142)
        sign = 1 if left > x - 0.001 else -1
        u = x + sign * 0.083
        w.box("Satin", u - 0.033, u + 0.033, z + 0.81, z + 1.12, d + 0.028, d + 0.015)
        w.post("Satin", u, d + 0.107, z + 0.855, z + 1.086, 0.019, 10)
        for y in (z + 0.873, z + 1.067):
            w.box("Satin", u - 0.016, u + 0.016, y - 0.016, y + 0.016, d + 0.11, d + 0.019)
        w.box("Satin", u - 0.021, u + 0.021, z + 0.833, z + 0.864, d + 0.122, d + 0.016)


def shopfront(w, a, b, t, doors, grid, cinema=False, turn=False):
    # Glass only outside the door leaves. Frame posts at the measured relative positions.
    z = min(w.ground(a), w.ground(b)) - 0.18
    transom = w.ground(DOOR) + 0.039 + 1.19 * H if cinema else 38.01
    if turn:
        transom = 39.36
    cursor = a
    stops = set(grid)
    for x in doors:
        threshold = w.ground(x) + 0.039
        l, r = x - PAIR / 2, x + PAIR / 2
        w.plane("B_ShopGlass", cursor, l, z, t, D)
        w.plane("B_ShopGlass", l, r, threshold + (H if cinema else 2.5), t, D)
        pair(w, x, threshold, cinema)
        stops.update([l, r])
        cursor = r
    w.plane("B_ShopGlass", cursor, b, z, t, D)
    for x in sorted(stops | ({b} if turn else {a, b})):
        lo = z
        hi = t
        if any(abs(x - u) < PAIR / 2 - 0.015 for u in doors):
            lo = transom
        if any(abs(abs(x - u) - PAIR / 2) < 0.015 for u in doors):
            hi = transom
            lo = w.ground(x) + (H if cinema else 2.5)
        w.plane(SEAL, x - 0.039, x + 0.039, lo, hi, D + 0.008)
        w.box(SILVER, x - 0.029, x + 0.029, lo, hi, D + 0.06, D - 0.085)
    for y in (transom, t - 0.031):
        w.plane(SEAL, a, b, y - 0.045, y + 0.045, D + 0.009)
        w.box(CAP, a, b, y - 0.033, y + 0.033, D + 0.069, D - 0.101)
    cuts = sorted({a, b, *grid, *[x + side * PAIR / 2 for x in doors for side in (-1, 1)]})
    for l, r in pairwise(cuts):
        if any(abs((l + r) / 2 - x) < PAIR / 2 for x in doors):
            continue
        # A sloped foot channel follows Phase 3A terrain across the longer bays.
        zl, zr = w.ground(l) + 0.088, w.ground(r) + 0.088
        w.mesh(
            "Satin",
            [
                (l, D + 0.043, z),
                (r, D + 0.043, z),
                (r, D + 0.043, zr),
                (l, D + 0.043, zl),
                (l, D - 0.12, zl),
                (r, D - 0.12, zr),
            ],
            [(0, 1, 2, 3), (3, 2, 5, 4)],
        )
    if not turn:
        w.box("Bronze", a, b, 39.346, 39.744, D + 0.132, D - 0.096)
        w.box("ShadowMetal", a, b, 40.382, t + 0.02, D + 0.135, -0.015)


def shade(w, a, b, posts, t):
    # K2 and B1. Thin horizontal fins in deep outrigger brackets, folded front channel.
    front = 1.935
    for d in np.linspace(0.4, 1.73, 10):
        w.box("Louver", a, b, 39.477, 39.531, d + 0.098, d)
    for z in (39.39, 39.608):
        w.box(CAP, a, b, z, z + 0.035, front, front - 0.183)
    w.box("Louver", a, b, 39.424, 39.61, front - 0.117, front - 0.177)
    for x in np.linspace(a + 0.028, b - 0.028, round((b - a) / 1.52) + 1):
        w.box(SILVER, x - 0.026, x + 0.026, 39.327, 39.589, front - 0.17, D + 0.124)
        w.box("Bronze", x - 0.067, x + 0.067, 39.296, 39.626, 0.37, 0.32)
    w.box("ShadowMetal", a, b, t - 0.024, t + 0.035, 0.94, -0.02)
    w.box(CAP, a, b, t + 0.02, t + 0.063, 0.951, 0.895)
    for x in posts:
        bottom = w.ground(x) - 0.067
        w.post(SILVER, x, 0.637, bottom, t, 0.266, 24)
        for h in (bottom + 0.131, 37.78, 39.762):
            w.post("Louver", x, 0.637, h, h + 0.016, 0.269, 24)
        w.post("Louver", x, 0.637, bottom, bottom + 0.132, 0.275, 24)


def shell(w, a, b, back, t):
    low = min(w.ground(a), w.ground(b)) - 0.32
    w.box("Reveal", a, b, low, t, back, back - 0.08)
    w.box("ShadowMetal", a, b, t - 0.031, t + 0.007, D + 0.022, back - 0.02)
    # Display volumes end just behind the facade, no modeled furniture.
    for x in (a, b):
        w.box("Reveal", x - 0.012, x + 0.012, low, t, D, back - 0.08)
    w.box("Lining", a, b, t - 0.496, t - 0.416, D - 0.066, back - 0.02)
    for l, r in zip(np.linspace(a, b, 13)[:-1], np.linspace(a, b, 13)[1:]):
        w.box("Plinth", l, r, low - 0.17, w.ground(l) - 0.046, D, back)


def cinema(root):
    w = Wall("Cinema_Storefront", root, cinema=True)
    a, b = LEFT, 33.52
    shell(w, a, b, -2.42, 40.69)
    w.box("EntryStone", -13.22, a, 34.91, 40.69, 0.316, -2.5)
    w.box("Plinth", -13.23, a + 0.012, 34.93, 35.322, 0.337, -0.22)
    # K1 normalized mullion stations, 0 and 1 are the paired door jambs.
    jamb = DOOR - PAIR / 2
    grid = [jamb + PAIR * r for r in (-1.0, -0.24, 1.24, 1.97, 2.67)] + list(
        np.linspace(-2.06, b - 1.46, 24)
    )
    shopfront(w, a, b, 40.68, [DOOR], grid, True)
    shade(w, a + 0.117, b - 0.05, [-3.61, 4.02, 11.53, 19.06, 26.6, 33.21], 40.69)
    # Deep neutral door zone and red lining beside it. A short red return
    # separates the clear threshold from the much longer cinema wall.
    # Only the low red strip is visible behind the left queue in K1.
    # Dark return and a shallow floor keep the neutral display plane outside.
    w.box("DarkRed", a, -10.04, 35.71, 36.49, -2.303, -2.42)
    w.box("Reveal", a, -5.86, 35.06, w.ground(DOOR) + 0.036, D - 0.09, -2.409)
    w.box("B_Shadow", DOOR - PAIR / 2, DOOR + PAIR / 2, 37.62, 38.018, D - 0.052, D - 0.085)
    # Serviceable kick below the red lining and a header in shadow.
    w.box("ShadowMetal", a, b, 39.282, 39.338, D - 0.031, -2.412)
    w.box("ShadowMetal", a, -3.14, 35.041, 35.282, -2.203, -2.305)
    # K1/K3. Short queue rails visible behind the left and right sidelights.
    # Leave both door leaves and the full center aisle clear.
    for l, r in [(-12.39, -10.28), (-7.045, -4.84)]:
        for x in np.linspace(l, r, 3):
            w.post("ShadowMetal", x, -0.695, 35.126, 36.104, 0.021, 10)
            w.post("ShadowMetal", x, -0.695, 35.127, 35.204, 0.117, 12)
        w.box("ShadowMetal", l, r, 36.017, 36.065, -0.679, -0.708)
    w.box("DarkRed", -7.16, -6.91, 35.01, 39.29, -0.928, -2.42)
    w.box("B_CinemaRed", -7.1, -3.15, 34.96, 39.61, -1.15, -1.26)
    w.box("DarkRed", -3.18, -3.08, 34.94, 40.48, -0.44, -1.27)
    w.box("B_CinemaRed", -3.14, b, 34.93, 40.53, -0.525, -0.64)
    w.box("Cove", -7.11, b, 39.18, 39.229, -0.362, -0.54)
    for x in np.linspace(-1.3, b - 1.3, 12):
        w.plane("DarkRed", x - 0.009, x + 0.009, 35.04, 39.14, -0.518)
    # K5. Glass remains below the deep copper surround. A dedicated pane
    # ends at the retained garden return, hiding the solid end of the shell.
    end = 50.85
    shopfront(w, b, end, 40.525, [], list(np.linspace(b, end, 12)[1:-1]), True, True)
    w.plane("B_CinemaRed", b, end, 35.66, 40.47, 0.079)
    w.plane("Cove", b, end, 39.315, 39.355, 0.088)
    w.post(SILVER, 50.18, 0.47, 36.31, 40.53, 0.255, 24)
    w.box("ShadowMetal", b, end, 40.411, 40.527, 0.44, 0.045)
    w.commit()
    sign = Wall("Cinema_Transom", root, cinema=True)
    z = w.ground(DOOR) + 0.039
    for h in (z + 2.961, z + 3.461):
        sign.box("ShadowMetal", DOOR - 2.476, DOOR + 2.476, h, h + 0.069, 0.485, 0.392)
    for x in (-10.08, -8.64, -7.24):
        sign.box("ShadowMetal", x - 0.029, x + 0.029, z + 2.972, 39.38, 0.466, 0.397)
        sign.box("ShadowMetal", x - 0.031, x + 0.031, 39.343, 39.402, 0.45, D)
    sign.film("ten", DOOR - 0.101, DOOR + 0.101, z + 2.514, z + 2.645, D + 0.022)
    # Matte pressure-applied decals. The two door sidelights stay clear.
    for x in (-12.545, -7.08):
        split = jamb + PAIR * (-1 if x < DOOR else 1.97)
        sign.film("word1", x, split - 0.051, z + 1.926, z + 2.24, D + 0.016)
        sign.film(
            "word2",
            split + 0.063,
            (jamb - 0.24 * PAIR - 0.079 if x < DOOR else jamb + 2.67 * PAIR - 0.079),
            z + 1.926,
            z + 2.24,
            D + 0.016,
        )
        sign.film("web", x + 0.026, split - 0.059, z + 1.751, z + 1.852, D + 0.016)
    sign.film("rug", -9.992, -9.732, z + 1.418, z + 1.683, D + 0.017)
    sign.film("mural1", 4.37, 11.173, 36.65, 38.705, D + 0.021)
    sign.film("mural2", 11.92, 18.702, 36.65, 38.705, D + 0.021)
    sign.commit()
    letters(w, "RUTGERS", DOOR - 2.481, DOOR + 0.378, z + 2.918, z + 3.617, 0.556, "SignRed")
    letters(w, "CINEMA", DOOR + 0.434, DOOR + 2.481, z + 2.918, z + 3.617, 0.556, "SignWhite")


def shops(root):
    w = Wall("Retail_West", root, -4.42, -0.08 / 27.9, -52)
    a, b = SHOP
    shell(w, a, b, -1.62, 40.69)
    # B1 identifies the coffee shop toward the western end, 16 Handles
    # beside the plaque. K3 confirms the separation between the two.
    doors = [-45.86, -32.67]
    grid = []
    for l, r in (
        (a, doors[0] - PAIR / 2),
        (doors[0] + PAIR / 2, -38.24),
        (-38.24, doors[1] - PAIR / 2),
        (doors[1] + PAIR / 2, b),
    ):
        grid.extend(np.linspace(l, r, 1 + round((r - l) / 1.36))[1:-1])
    shopfront(w, a, b, 40.68, doors, grid + [-38.24])
    shade(w, a + 0.06, b - 0.065, [-50.69, -43.03, -35.56, -28.02], 40.69)
    w.box("Bronze", -38.37, -38.16, 34.85, 40.62, D + 0.079, -1.65)
    w.box("EntryStone", b, -24.038, 34.78, 40.69, 0.305, -1.634)
    w.box("Plinth", b - 0.015, -24.03, 34.78, 35.28, 0.332, -0.064)
    w.box("ShadowMetal", -24.889, -24.44, 36.86, 37.324, 0.332, 0.302)
    w.film("plaque", -24.884, -24.445, 36.865, 37.319, 0.339)
    # Clerestory, back wall and separation piers only. No guessed displays.
    for l, r, m in ((a, -38.37, "Lining"), (-38.16, b, "ShopPearl")):
        w.box(m, l, r, 35.06, 38.045, -1.57, -1.61)
        w.box("Cove", l, r, 38.597, 38.638, -1.041, -1.435)
        for x in np.arange(l + 1.38, r, 2.77):
            w.box("Reveal", x - 0.047, x + 0.047, 35, 39.38, -1.34, -1.62)
    w.commit()
    signs = Wall("Retail_Signs", root, -4.42, -0.08 / 27.9, -52)
    for l, r in [(-49.76, -43.94), (-33.67, -28.82)]:
        for u in np.linspace(l + 0.34, r - 0.34, 3):
            signs.box("ShadowMetal", u - 0.018, u + 0.018, 38.303, 39.448, 0.493, 0.434)
            signs.box("ShadowMetal", u - 0.02, u + 0.02, 39.348, 39.411, 0.47, 0.314)
        signs.box("ShadowMetal", l, r, 38.375, 38.497, 0.558, 0.423)
    signs.film("coffee", -49.902, -43.778, 38.119, 38.76, 0.57)
    signs.film("disk", -33.915, -32.992, 37.993, 38.916, 0.588)
    signs.film("yogurt", -32.977, -28.58, 38.084, 38.867, 0.586)
    signs.film("disk", -36.995, -36.22, 38.122, 38.897, D + 0.018)
    signs.commit()


def junction(root):
    # Thin bases on existing jambs. Faces within the recessed walk keep
    # the original width. No post, paving or curb in either passage.
    w = Wall("Entry_Jambs", root, origin=0, slope=0, zero=0)
    for a, b in ((-24.037, -23.503), (-14.699, -13.205)):
        w.box("Plinth", a, b, 34.86, 35.328, 5.42, 5.277)
        w.box("Bronze", a, b, 40.546, 40.61, 5.436, 5.298)
    w.box("EntryStone", -52.055, -51.91, 34.69, 40.69, 4.665, 2.714)
    # Flush detail on the existing soffit, preserving the outer opening.
    for x in (-22.023, -19.1, -16.18):
        w.post("Cove", x, 4.18, 41.978, 41.991, 0.079, 12)
    w.commit()


def apply(objects, root):
    finishes.install()
    open_front(objects)
    cinema(root)
    shops(root)
    junction(root)
    # The G5 soffit is warm and slatted. Keep every existing rib and its clearance.
    for key in ("Passage ceiling", "Soffits"):
        m = objects["Facade B / " + key].data
        if key == "Passage ceiling":
            m.materials[0] = mat("Lining")
        else:
            m.materials.append(mat("Bronze"))
            for p in m.polygons:
                if (objects["Facade B / " + key].matrix_world @ p.center).z < 6:
                    p.material_index = len(m.materials) - 1
