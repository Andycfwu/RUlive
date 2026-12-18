"""Two independent courtyard models, with terraces tied to the Phase 1 point cloud."""

import math

import numpy as np
import shapely as sh
from court_grades import FRAMES, TABLES, b_grade, c_grade, c_line, grade
from shapely.geometry import LineString, Polygon, box
from terrain import beam, cuboid, edge, prism, rod, sheet


def wall(k, a, b, z, depth=0.76, lights=True):
    """Centers run so the lawn face is on the right of the tangent."""
    name = f"Terrain / {k} terrace walls"
    a = np.array(a)
    b = np.array(b)
    length = np.linalg.norm(b - a)
    n = max(1, round(length / 2.36))
    d = (b - a) / length
    out = np.array([d[1], -d[0]])
    # A continuous concrete core behind individually jointed caps and faces.
    beam(name, "Stone", (*a, z - 0.6), (*b, z - 0.6), depth - 0.024, 1.14)
    for i in range(n):
        p = a + d * (length * i / n + 0.009)
        q = a + d * (length * (i + 1) / n - 0.009)
        beam(name, "Curb", (*p, z - 0.327), (*q, z - 0.327), depth, 0.53)
        beam(name, "Trim", (*p, z - 0.033), (*q, z - 0.033), depth + 0.022, 0.066)
        if lights and i % 2 == 0:
            mid = (p + q) * 0.5 + out * (depth * 0.5 + 0.012)
            beam(name, "Frame", (*mid, z - 0.355), (*mid, z - 0.12), 0.091, 0.027)
            mid += out * 0.016
            beam(name, "Type", (*mid, z - 0.325), (*mid, z - 0.146), 0.054, 0.016)
    return LineString([a, b]).buffer(depth * 0.5 - 0.01, cap_style=2)


def steps(k, x, v0, v1, lo, hi):
    # Three treads in each of the two visible runs. The clear width and
    # individual tread depths are approximate, based on the point transitions.
    g = "Terrain / " + k + " terrace steps"
    for i in range(3):
        left = x - 0.62 + i * 0.415
        top = lo + (i + 1) * (hi - lo) / 3
        cuboid(g, "Curb", left, v0, lo - 0.45, left + 0.416, v1, top - 0.042)
        cuboid(g, "Trim", left - 0.026, v0, top - 0.042, left + 0.414, v1, top)
        cuboid(g, "Frame", left - 0.009, v0 + 0.51, top - 0.124, left + 0.01, v0 + 1.27, top - 0.066)
        cuboid(g, "Type", left - 0.014, v0 + 0.57, top - 0.114, left - 0.007, v0 + 1.21, top - 0.077)
    return box(x - 0.61, v0, x + 0.61, v1)


def ground(k):
    b = k == "B"
    frame = FRAMES[k]
    h = b_grade if b else c_grade
    x0, x1 = (26.46, 28.77) if b else (108.48, 110.79)
    z0, z1, z2 = (35.67, 36.16, 36.56) if b else (36.56, 37.015, 37.423)
    v0, v1 = (14.47, 18.92) if b else (14.42, 18.97)
    end0, end1 = (29.12, 31.46) if b else (30.02, 30.14)
    cuts = []
    for x, lo, hi, end in [(x0, z0, z1, end0), (x1, z1, z2, end1)]:
        top = hi + 0.038 if (b and x == x1) else hi + 0.006
        for y0, y1 in [(9.95, v0), (v1, end)]:
            cuts.append(wall(k, (x, y1), (x, y0), top, 0.73))
        cuts.append(steps(k, x, v0, v1, lo, hi))

    if b:
        cuts.extend(
            [
                wall(k, (0.05, 29.48), (26.825, 29.48), 36.17, 0.74),
                wall(k, (10.1, 31.78), (29.13, 31.78), 36.604, 0.68),
            ]
        )
        turf = Polygon(
            [
                (-10.32, 14.54),
                (26.5, 14.54),
                (26.5, 29.48),
                (0.06, 29.48),
                (0.06, 32.06),
                (-7.9, 32.06),
                (-7.9, 28.25),
                (-10.32, 28.25),
            ]
        )
        strip = box(26.45, 10, 28.77, 31.79) | box(0, 29.48, 28.77, 31.79)
        strip = strip - box(26.3, v0, 28.94, v1)
        beds = [
            box(-30.6, 10.8, -25, 38.36),
            box(-14, 35.5, 28.35, 39.04),
            box(-13.96, 28.26, -7.9, 32.03),
            box(-14, 10.1, 26.45, 14.54),
        ]
        pad = box(25.73, v0, 29.5, v1)
    else:
        # The end wall in C turns onto a diagonal and fades into the ramp.
        start = 108.12
        for x, q, z in [(start, 110.45, 37.025), (110.45, 124.9, 37.447)]:
            t = np.array([x, c_line(x)])
            end = np.array([q, c_line(q)])
            cuts.append(wall(k, end, t, z, 0.64))
        turf = Polygon(
            [
                (110.78, 14.53),
                (150.15, 14.53),
                (150.15, 31.7),
                (148.98, 32.06),
                (138.16, 32.06),
                (111.2, c_line(111.2)),
                (110.78, c_line(110.78)),
            ]
        )
        strip = box(108.44, 10, 110.79, 30.36) - box(108.3, v0, 111, v1)
        beds = [
            box(164.4, 10.1, 167.55, 38.72),
            box(108.3, 35.5, 151.8, 39.21),
            box(110.82, 10, 151.8, 14.53),
            Polygon([(111, 27.2), (124.5, 28.43), (124.5, 30.94), (111, 30.16)]),
        ]
        pad = box(107.68, v0, 111.65, v1)
    exclusion = sh.union_all(cuts)
    # Small openings in the pavement around trees on each end.
    stem_positions = (
        [(32, 20.6), (32.8, 28.1), (-21.4, 18.4), (-21.3, 24.1), (-21.5, 30.6)]
        if b
        else [(105.15, 27.0), (107.36, 24.4), (158.7, 17.6), (159, 24.3), (159.2, 30.0)]
    )
    from shapely.geometry import Point

    beds.extend(Point(x, y).buffer(0.57, quad_segs=5) for x, y in stem_positions)
    patches = []
    remainder = frame - exclusion
    for name, material, mask in [
        ("Landings", "Walk", pad),
        ("Borders", "Moss", sh.union_all(beds)),
        ("Lawn", "Turf", turf),
        ("Terrace grass", "Turf", strip),
        ("Paving", "Walk", frame),
    ]:
        region = mask & remainder
        if region.area < 0.001:
            continue
        remainder = remainder - region
        g = ("Paths" if material == "Walk" else "Terrain") + " / " + k + " " + name
        patches.append((name, region))
        # Clip at the actual faces rather than interpolating a ramp across a wall.
        sheet(g, material, region, h, 0.92 if material != "Walk" else 1.25)
        edge(g, material, region, h, lambda q: h(q) - 0.31)
    assert remainder.area < 0.01
    # Keep the new terrace edges continuous against the original court perimeter.
    edge("Terrain / " + k + " court skirt", "Stone", frame, h, lambda q: h(q) - 1.08)
    p = dict(patches)
    return p["Paving"]


def platform():
    # Isolated oblique concrete seat in C, on a rectangular pavement inset.
    g = "Terrain / C lawn seat"

    def pt(i, j):
        return (137.05 + i * 0.994 + j * 0.109, 28.78 - i * 0.109 + j * 0.994)

    def slab(x0, y0, x1, y1, z0, z1, mat):
        prism(g, mat, Polygon([pt(x0, y0), pt(x1, y0), pt(x1, y1), pt(x0, y1)]), z0, z1)

    slab(0, -1.08, 8.66, 1.04, 37.03, 37.375, "Curb")
    slab(0.12, 0.21, 8.51, 0.88, 37.31, 37.73, "Stone")
    for i in range(5):
        slab(0.08 + i * 1.69, 0.16, 0.08 + (i + 1) * 1.69 - 0.016, 0.93, 37.73, 37.802, "Trim")
    slab(5.93, -0.15, 7.68, 0.19, 37.37, 37.75, "Curb")


def bench(k, x, y):
    g = f"Furniture / {k} courtyard benches"
    z = grade(k, x, y)
    for shift in [-0.72, 0.72]:
        cuboid(
            g, "Frame", x + shift - 0.052, y - 0.2, z - 0.07, x + shift + 0.052, y + 0.21, z + 0.385
        )
    for strip in range(5):
        v = y - 0.275 + strip * 0.114
        cuboid(g, "Seat", x - 1.025, v, z + 0.38, x + 1.025, v + 0.1, z + 0.445)


def dining(k, idx, x, y):
    g = f"Furniture / {k} table {idx}"
    z = grade(k, x, y)
    rod(g, "Frame", (x, y, z - 0.065), (x, y, z + 0.062), 0.24, 16)
    rod(g, "Iron", (x, y, z + 0.035), (x, y, z + 0.72), 0.069, 10)
    rod(g, "Frame", (x, y, z + 0.664), (x, y, z + 0.715), 0.61, 24)
    rod(g, "Steel", (x, y, z + 0.715), (x, y, z + 0.743), 0.587, 24)
    rod(g, "Frame", (x, y, z + 0.736), (x, y, z + 0.75), 0.04, 8)
    # Freestanding metal chairs. There is no evidence for cafe umbrellas here.
    for i in range(4):
        angle = i * math.pi * 0.5 + (0.31 if idx == 1 else -0.28) + (0.12 if k == "C" else 0)
        d = np.array([math.cos(angle), math.sin(angle)])
        n = np.array([-d[1], d[0]])
        center = np.array([x, y]) + d * (0.876 + 0.044 * math.sin(i * 3.2 + idx))
        base = grade(k, *center)

        def pt(t, s, h, center=center, d=d, n=n, base=base):
            return (*list(center + t * d + s * n), base + h)

        for sign in [-1, 1]:
            for back in [-1, 1]:
                rod(
                    g,
                    "Frame",
                    pt(0.21 * back, 0.213 * sign, -0.032),
                    pt(0.173 * back, 0.19 * sign, 0.414),
                    0.021,
                    6,
                )
            rod(g, "Frame", pt(0.17, 0.197 * sign, 0.38), pt(0.257, 0.197 * sign, 0.812), 0.023, 6)
        beam(g, "Iron", pt(0, -0.235, 0.414), pt(0, 0.235, 0.414), 0.435, 0.055)
        for h in [0.586, 0.676, 0.766]:
            t = 0.17 + 0.087 * (h - 0.38) / 0.432
            beam(g, "Frame", pt(t, -0.227, h), pt(t, 0.227, h), 0.037, 0.071)


def paving(k, walk):
    # Sparse saw-cut lines on the two paved ends. No geometry outside the site.
    for x0, x1 in [(-25, -10.4), (29.4, 38.46)] if k == "B" else [(98.25, 107.6), (150.38, 164.25)]:
        lines = [box(x, 10, x + 0.019, 38.91) for x in np.arange(x0 + 0.7, x1, 2.38)]
        lines += [box(x0, y, x1, y + 0.019) for y in np.arange(11.6, 38.8, 2.38)]
        g = sh.union_all(lines) & walk
        h = b_grade if k == "B" else c_grade
        sheet("Paths / " + k + " court joints", "Joint", g, lambda p, h=h: h(p) + 0.007, 1.05)


def make_courts():
    for k in ("B", "C"):
        walk = ground(k)
        paving(k, walk)
        if k == "C":
            platform()
        for idx, (x, y) in enumerate(TABLES[k], 1):
            dining(k, idx, x, y)
        if k == "B":
            for y in (17.31, 20.04, 22.83, 25.54):
                bench(k, -12.24, y)
            for y in (26.01, 29.4):
                bench(k, 33.42, y)
        else:
            bench(k, 104.3, 12.52)
            bench(k, 161.12, 19.43)
