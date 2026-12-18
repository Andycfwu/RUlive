"""Reference-based structures, street furniture and LiDAR canopy candidates."""

import math

import numpy as np
from scipy.spatial import ConvexHull
from shapely.geometry import Point
from terrain import (
    DATA,
    ROOT,
    Z,
    add,
    beam,
    cube_faces,
    cuboid,
    dump,
    layer,
    part,
    records,
    rod,
    uv,
)

rng = np.random.default_rng(59)


def shelter():
    raw = records(DATA / "ground/roof_vertices.csv")
    fit = np.array(
        [[*uv([float(r["easting"]), float(r["northing"])]), float(r["roof_z_m"])] for r in raw]
    ).reshape(3, 3, 3)
    roof = "Shelter / Folded canopy"
    # Two halves on each side of the low seam. Every surveyed control is preserved.
    for i in (0, 1):
        for j in (0, 1):
            top = fit[[i, i + 1, i + 1, i], [j, j, j + 1, j + 1]]
            faces = [
                face
                for k, face in enumerate(cube_faces)
                if k < 2
                or (k == 2 and j == 0)
                or (k == 4 and j == 1)
                or (k == 3 and i == 1)
                or (k == 5 and i == 0)
            ]
            add(roof, "Canopy", np.vstack([top - [0, 0, 0.078], top]), faces)

    def section(t):
        return fit[:, 0, :] * (1 - t) + fit[:, 2, :] * t

    def under(x, t, d=0.108):
        p = section(t)
        return (p[1] + abs(x) * (p[int(np.sign(x)) + 1] - p[1])) - [0, 0, d]

    for x in (-1, -0.67, -0.33, 0, 0.5, 1):
        beam(roof, "Frame", under(x, 0), under(x, 1), 0.073, 0.088)
    for t in np.linspace(0.006, 0.994, 13):
        for x in [-1, 1]:
            beam(roof, "Steel", under(0, t, 0.092), under(x, t, 0.092), 0.043, 0.05)
    for row in records(ROOT.parent / "phase-1b/support_axes_estimate.csv"):
        g = "Shelter / Rib " + row["axis"]
        t = float(row["station_from_sw_m"]) / 22.008
        p = under(0.04, t)
        z = Z(*p[:2]) + 0.047
        foot = np.array([*p[:2], z])
        rod(g, "Iron", foot - [0, 0, 0.11], foot + [0, 0, 0.18], 0.178, 12)
        rod(g, "Iron", foot, foot + [0, 0, 1.31], 0.108, 12)
        for sign in [-1, 1]:
            a = foot + [0, 0, 0.89]
            b = p - [0, 0, 0.35]
            d = under(0.94 * sign, t, 0.202)
            beam(g, "Frame", under(0, t, 0.168), under(sign, t, 0.168), 0.128, 0.135)
            prev = a
            for v in np.linspace(0.1, 1, 10):
                q = a * (1 - v) ** 2 + 2 * b * v * (1 - v) + d * v * v
                rod(g, "Iron", prev, q, 0.088 - v * 0.029, 9)
                prev = q
        rod(g, "Iron", foot + [0, 0, 1.22], under(0, t, 0.18), 0.064)
        for x in [-0.75, -0.35, 0.6]:
            q = under(x, t, 0.34)
            beam(g, "Trim", q - [0, 0.38, 0], q + [0, 0.38, 0], 0.094, 0.06)
    g = "Shelter / Seat walls"
    for a, b in [(-94.3, -85.38), (-80.8, -72.28)]:
        for v in np.linspace(a, b, 5)[:-1]:
            y = v + (b - a) / 4
            z = Z(-47.4, (v + y) / 2)
            cuboid(g, "Stone", -47.82, v, z - 0.05, -47.12, y - 0.02, z + 0.43)
            cuboid(g, "Trim", -47.86, v, z + 0.43, -47.08, y - 0.02, z + 0.52)
    for x, y in [(-53.2, -71.2), (-53.1, -95.5)]:
        z = Z(x, y)
        rod(g, "Iron", (x, y, z), (x, y, z + 3.05), 0.042)
        cuboid(g, "Trim", x - 0.06, y - 0.29, z + 2.22, x + 0.03, y + 0.29, z + 3.11)
        cuboid(g, "Fabric", x - 0.073, y - 0.29, z + 2.8, x + 0.047, y + 0.29, z + 3.1)


def bridge():
    # The diagonal walk is bounded by two separately traced rain garden beds.
    g = "Bridge / Garden deck"
    p = np.array([58.04, 24.86])
    q = np.array([79.18, 2.29])
    d = q - p
    L = np.linalg.norm(d)
    n = np.array([-d[1], d[0]]) / L
    zm = max(Z(*(p + t * d)) for t in np.linspace(0, 1, 30))

    def pt(t, off, h):
        z = (1 - t) * Z(*p) + t * Z(*q)
        return np.array(
            [*(p + t * d + n * off), z + 0.076 + h + math.sin(math.pi * t) * (zm - z + 0.14)]
        )

    for i in range(80):
        l = (i + 0.5) / 80
        beam(g, "Seat", pt(l, -1.85, -0.07), pt(l, 1.85, -0.07), L / 80 - 0.008, 0.13)
    for j in [-1, 1]:
        g = "Bridge / Balustrade"

        def at(t, z, j=j):
            return pt(t, 1.78 * j, z)

        for t in np.linspace(0, 1, 18):
            beam(g, "Frame", at(t, -0.08), at(t, 1.08), 0.075)
        for k in range(17):
            t = k / 17 + 0.0001
            for h in [0.09, 0.22, 0.35, 0.48, 0.61, 0.74, 0.87, 1.07]:
                rod(g, "Frame", at(t, h), at(t + 1 / 17 - 0.0002, h), 0.037 if h > 1 else 0.011, 6)
            beam(g, "Seat", at(t, 1.116), at(t + 1 / 17 - 0.0002, 1.116), 0.126, 0.06)


def hull(g, m, center, radii, count=22):
    # Outward-facing irregular faceted crowns, with reproducible variation.
    vec = rng.normal(size=(count, 3))
    vec /= np.linalg.norm(vec, axis=1)[:, None]
    vec = np.vstack([vec, [0, 0, 1], [0, 0, -1]])
    pts = vec * np.array(radii) * rng.uniform(0.91, 1.05, (len(vec), 1))
    pts[-2:, 2] = [radii[2], -radii[2]]
    mesh = ConvexHull(pts)
    faces = mesh.simplices.copy()
    rev = np.linalg.det(pts[faces]) < 0
    faces[rev] = faces[rev, ::-1]
    add(g, m, pts + np.array(center), faces.tolist())


def trees():
    from court_grades import FRAMES, grade

    for p, d in layer("trees"):
        g = "Trees" if d["quality"] == "distinct" else "Trees review"
        x, y = p.coords[0]
        z = Z(x, y)
        for k, frame in FRAMES.items():
            if frame.contains(p):
                # The measured points are canopy centers, not stem surveys.
                # Offset two inferred C stems clear of the table and first wall.
                if k == "C" and 103.7 < x < 104.3 and 26 < y < 28:
                    x = 105.15
                if k == "C" and 107.6 < x < 108.2 and 23 < y < 25:
                    x = 107.36
                z = grade(k, x, y)
        h = float(d["p95_h_m"])
        r = float(d["r90_m"])
        trunk = max(0.075, min(0.23, r * 0.057))
        m = rng.choice(["Leaf", "Foliage", "Shade"], p=[0.32, 0.52, 0.16])
        rod(g + " / Trunks", "Trunk", (x, y, z - 0.14), (x, y, z + h * 0.69), trunk, 7, tip=0.046)
        tall = min(h * 0.387, r * 1.21)
        hull(g + " / Crowns", m, (x, y, z + h - tall), (r * 0.83, r * 0.83, tall), 28)
        ang = rng.uniform(0, 6.28)
        for i in range(3):
            a = ang + i * 2.094
            u, v = x + r * 0.46 * math.cos(a), y + r * 0.46 * math.sin(a)
            top = z + h - tall * rng.uniform(1.04, 1.4)
            rod(
                g + " / Trunks",
                "Trunk",
                (x, y, z + h * 0.29),
                (u, v, top),
                trunk * 0.52,
                5,
                tip=0.025,
            )
            hull(g + " / Crowns", m, (u, v, top), (r * 0.59, r * 0.56, tall * 0.61), 14)


def lamp(x, y, double=False, flag=False):
    z = Z(x, y)
    g = "Furniture / Disc lights"
    h = 7.35 if double else 4.75
    rod(g, "Iron", (x, y, z - 0.1), (x, y, z + h), 0.084, 9, 0.062)
    rod(g, "Frame", (x, y, z - 0.06), (x, y, z + 0.36), 0.126)
    for k in [-1, 1] if double else [0]:
        u, v = (x, y + k * 0.94) if x < -54 and y < -30 else (x + k * 0.94, y)
        if double:
            rod(g, "Frame", (x, y, z + h - 0.58), (u, v, z + h - 0.18), 0.062)
        rod(g, "Trim", (u, v, z + h - 0.16), (u, v, z + h + 0.03), 0.146, 10, 0.32)
        rod(g, "Iron", (u, v, z + h + 0.03), (u, v, z + h + 0.123), 0.377, 14, 0.32)
    if flag:
        for dz in [h - 2.97, h - 0.99]:
            beam(g, "Frame", (x, y, z + dz), (u + 0.06, v + 0.06, z + dz), 0.042)
        beam(
            g,
            "Fabric",
            (x + (u - x) * 0.15, y + (v - y) * 0.15, z + h - 1.98),
            (u, v, z + h - 1.98),
            0.03,
            1.95,
        )


def cafe(x, y):
    g = "Furniture / Outdoor cafe"
    z = Z(x, y) + 0.055
    rod(g, "Steel", (x, y, z), (x, y, z + 2.9), 0.035)
    rod(g, "Seat", (x, y, z + 0.72), (x, y, z + 0.794), 0.62, 18)
    rod(g, "Fabric", (x, y, z + 2.24), (x, y, z + 2.83), 1.55, 8, 0.05)
    for t in np.arange(4) * math.pi / 2:
        a, b = x + math.cos(t) * 0.91, y + math.sin(t) * 0.91
        rod(g, "Frame", (a, b, z - 0.035), (a, b, z + 0.44), 0.048)
        rod(g, "Frame", (a, b, z + 0.42), (a, b, z + 0.486), 0.235, 8)
        beam(
            g,
            "Steel",
            (a + math.cos(t) * 0.22, b + math.sin(t) * 0.22, z + 0.44),
            (a + math.cos(t) * 0.28, b + math.sin(t) * 0.28, z + 0.835),
            0.075,
        )


def court_edges():
    from court_grades import FRAMES, grade

    for p, d in layer("landscape"):
        if not any(v in d["name"].lower() for v in ("court", "diagonal", "court beds")):
            continue
        for a in part(p):
            for x, y in rng.uniform(a.bounds[:2], a.bounds[2:], (round(a.area * 0.56), 2)):
                pt = Point(x, y)
                if not a.contains(pt) or a.exterior.distance(pt) > 2.4:
                    continue
                h = Z(x, y)
                for court, frame in FRAMES.items():
                    if frame.contains(pt):
                        h = grade(court, x, y)
                hull(
                    "Furniture / Garden grasses",
                    rng.choice(["Grass", "Leaf"]),
                    (x, y, h + 0.18),
                    (0.43, 0.42, 0.4),
                    11,
                )


def furniture():
    court_edges()
    for x in [-48, -28, -13.2, 12, 32, 52, 74, 97, 118, 139, 160, 181]:
        lamp(x, -14.02, True, x in (-48, -13.2, 32, 74, 118, 160))
    for y in [-128, -105, -83, -61, -42, -14]:
        lamp(-75.1, y, True, y in (-128, -83, -42))
    for y in [-122, -98, -67, -47]:
        lamp(-54.15, y)
    for y in [-134, -116, -101, -88, -72, -58, -42, -26]:
        lamp(-105.1, y)
    for y in [-100, -86, -69, -52, -35, -18]:
        lamp(-88.5, y)
    for x in [55.7, 80.8]:
        for y in [3, 21, 40, 56]:
            lamp(x, y)
    for x in [-43.3, -39.3, -35.3, -31.3]:
        cafe(x, -9.76)
    for y in [-125, -121, -117, -113, -49, -45, -41, -37]:
        cafe(-101.5, y)
    for x, y in [
        (-54, -96),
        (-53.2, -70),
        (-76.8, -98),
        (-109, -70),
        (-76, -43),
        (-46, -13),
        (-25, -12),
        (1.5, -13),
        (47, -13),
        (82, 36),
        (56, 29),
    ]:
        g = "Furniture / Bins"
        for dx in [0, 0.78]:
            h = Z(x + dx, y)
            rod(g, "Frame", (x + dx, y, h), (x + dx, y, h + 1.04), 0.32, 12)
            rod(g, "Steel", (x + dx, y, h + 0.99), (x + dx, y, h + 1.09), 0.347, 12)
            rod(g, "Iron", (x + dx, y, h + 1.089), (x + dx, y, h + 1.098), 0.22, 12)
    for x, y in [
        (-108, -101),
        (-108, -69),
        (-110, -52),
        (-110, -33),
        (-42, -7),
        (-30, -7),
        (-12.9, -7),
        (-3.4, -6.7),
        (28, -7),
        (41, -7),
    ]:
        h = Z(x, y)
        g = "Furniture / Pots"
        rod(g, "Stone", (x, y, h), (x, y, h + 0.86), 0.31, 12, 0.52)
        hull(g, "Grass", (x, y, h + 1), (0.53, 0.53, 0.48))
    for g, att in layer("landscape"):
        if att["name"] != "A plaza bed":
            continue
        x, y, u, v = g.bounds
        if v - y < 2:
            continue
        group = "Furniture / A seat walls"
        for yi in np.arange(y, v, 1.52):
            end = min(v, yi + 1.49)
            if end - yi < 0.09:
                continue
            h = Z(x, (yi + end) / 2)
            cuboid(group, "Stone", x - 0.18, yi, h - 0.03, x + 0.23, end, h + 0.42)
            cuboid(group, "Trim", x - 0.21, yi, h + 0.42, x + 0.25, end, h + 0.49)
            if yi == y:
                cuboid(
                    group,
                    "Iron",
                    x - 0.222,
                    yi + 0.02,
                    h + 0.21,
                    x - 0.21,
                    min(end, yi + 0.44),
                    h + 0.29,
                )
        for pt in rng.uniform([x + 0.15, y], [u, v], size=(round(g.area * 1.65), 2)):
            if not g.contains(Point(pt)):
                continue
            h = Z(*pt)
            hull(
                "Furniture / Perennials",
                rng.choice(["Grass", "Foliage"]),
                (*pt, h + 0.16),
                (0.38, 0.36, 0.33),
                11,
            )


if __name__ == "__main__":
    shelter()
    bridge()
    trees()
    furniture()
    from courtyards import make_courts

    make_courts()
    dump("details")
