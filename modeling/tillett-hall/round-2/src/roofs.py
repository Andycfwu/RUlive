"""Envelope footprints in local metres. A jog is retained where the evidence turns."""

from mesh import *

box = sh.box


def run(points, width):
    return sh.LineString(points).buffer(width / 2, cap_style="flat", join_style="mitre")


def rects(*rr):
    return sh.union_all([box(*r) for r in rr])


def shapes():
    return {
        8: run(
            [
                (42.51, -43.96),
                (46.25, -43.84),
                (49.6, -43.98),
                (52.45, -46.05),
                (65.24, -46.59),
            ],
            1.39,
        )
        | run([(48.15, -44.25), (48.35, -49.98), (50.23, -49.98)], 0.96),
        10: sh.Polygon(
            [
                (26.1, -50.4),
                (26.07, -47.75),
                (26.87, -46.85),
                (27.3, -46.85),
                (27.19, -45.4),
                (29.9, -43.36),
                (33.15, -43.36),
                (34.6, -42.50),
                (39.56, -42.45),
                (39.56, -44.37),
                (35.2, -44.52),
                (33.3, -45.5),
                (30, -45.5),
                (28, -46.6),
                (28.22, -49.7),
                (28.45, -50.38),
            ]
        ).buffer(0),
        11: box(67.84, -30, 73.47, -23.89),
        12: rects((28.28, -51.25, 38.05, -48.43), (29.8, -48.44, 32.1, -47.42)),
        13: box(48.66, -35.96, 58.54, -32.58),
        14: box(66.35, -57.1, 69.6, -47.61),
        16: run(
            [(38.83, -49.96), (44.08, -49.96), (45.24, -48.65), (45.58, -40.03)], 1.03
        ),
        17: sh.Polygon(
            [
                (11.32, -21.9),
                (13.17, -21.9),
                (13.18, -13.53),
                (12.25, -13.53),
                (11.91, -20.52),
                (11.32, -21.15),
            ]
        ),
        18: run([(12.16, -35.48), (12.16, -46.73), (23.96, -46.93)], 0.57),
        22: run([(67.62, -23.65), (67.62, -29.71), (71, -29.71)], 0.91),
    }


def secondary(T):
    deck = 44.166
    f = shapes()
    # Adjacent heights have separate outlines and meet without duplicate tops.
    for i, g1 in f.items():
        if i == 11:
            g1 = g1 - f[22]
        if i == 8:
            g1 = g1 - f[16]
        if i == 10:
            g1 = g1 - f[12]
        if i == 17:
            g1 = g1 - box(4.76, -22.52, 11.2, -15.85)
        assert g1.is_valid and P.contains(g1)
        h = float(levels[i]["H_NAVD88"])
        tag = f"R{i:02d}"
        T.sides(tag, "Plant", g1, 54.364 if i == 17 else deck, h - 0.086)
        T.sides(tag, "Coping", g1, h - 0.086, h)
        T.flat(tag, "Coping" if i in [18, 22, 16] else "Roof", g1, h)
    S = Mesh()
    # Test the outer L, the two other runs and the rim over R13 independently.
    for i, geom, base in [
        (15, run([(9.3, -0.23), (16.76, -0.23), (16.35, -22.31)], 0.73), 54.364),
        (19, run([(42.94, -22.83), (42.8, -29.5), (42, -36.4)], 0.92), 44.166),
        (
            20,
            box(48.31, -35.92, 58.6, -32.36) - box(49.1, -35.28, 57.98, -33.05),
            45.169,
        ),
    ]:
        S.solid(f"R{i:02d}", "Study", geom, base, float(levels[i]["H_NAVD88"]))
    S.write("studies/Minor.glb", "Study")
    J = Mesh()
    w = Face(J, "R09", *p[19:21])
    w.bar("Study", -3.46, 30.42, 40.267, 40.421, 0.46, 1.5)
    J.write("studies/Strip.glb", "Study")
