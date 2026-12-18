"""Illustrative terrain and walk proposals only. No preview faces in the asset."""

from mesh import *
from contact import Delaunay

import sys
tie_test = "--ties" in sys.argv
group("Ground")
pts = list(ground[~sh.contains_xy(plan, ground[:, 0], ground[:, 1])])
for s in obs:
    if not s["near_H"]:
        continue
    w = edge(int(s["v1"]))
    for d in [-0.52, 0.15]:
        pts.append(w.pt(w.l - float(s["along_m"]), float(s["near_H"]), d))
pts = np.vstack([pts, np.load(ROOT / ".work/horizon.npy")])
# Clear the footprint of each illustrative walk in this study only.
for i, l, r, D, z in [(0, -0.1, 9.37, 8.7, 37.9), (9, 0.04, 1.8, 5.9, 34.12)]:
    if i == 9 and not tie_test:
        continue
    w = edge(i)
    rel = pts[:, :2] - w.p
    x = rel @ w.x
    d = rel @ w.d
    mask = (x > l - 0.85) & (x < r + 0.85) & (d > -0.62) & (d < D + 0.63)
    pts[mask, 2] = np.minimum(
        pts[mask, 2],
        (
            (z - 0.09 - 0.014 * d[mask])
            if i == 0
            else z - 0.073 - 0.16 * np.maximum(0, d[mask] - 1.42)
        ),
    )
for tri in pts[Delaunay(pts[:, :2]).simplices]:
    if np.linalg.norm(tri[:, :2] - np.roll(tri[:, :2], 1, axis=0), axis=1).max() > 5:
        continue
    u, y, h = tri.mean(0)
    # Clip study graphics at the straight walk edge instead of assigning jagged triangles.
    boundary = box(-42, 8.08, 0, 11.52) if u < 2 and y > 5 else box(69.5, -36, 96, 4)
    m = "Paving" if u < 2 and y > 5 else "Lot"
    poly = Polygon(tri[:, :2])
    if boundary.covers(poly):
        face(m, *tri)
    elif not boundary.intersects(poly):
        face("Lawn", *tri)
    else:
        plane = np.linalg.solve(np.c_[tri[:, :2], np.ones(3)], tri[:, 2])
        for a, b in [(poly & boundary, m), (poly - boundary, "Lawn")]:
            for patch in sh.get_parts(sh.constrained_delaunay_triangles(a)):
                if patch.area > 1e-5:
                    face(
                        b,
                        *[
                            (x, y, plane @ [x, y, 1])
                            for x, y in list(sh.orient_polygons(patch).exterior.coords)[
                                :-1
                            ]
                        ]
                    )
group("ForkStudy")


def strip(w, l, r, stations, m):
    for (a, b, c), (e, f, g) in zip(stations, stations[1:]):
        q = [w.pt(l, b, a), w.pt(l, f, e), w.pt(r, g, e), w.pt(r, c, a)]
        face(m, *q[:3])
        face(m, q[0], q[2], q[3])
        for j, p in enumerate(q):
            t = q[j - 1]
            drop = np.array([0.0, 0.0, 1.25])
            if j == 0 and a != stations[0][0] or j == 2 and e != stations[-1][0]:
                continue
            face("Lintel", t - drop, p - drop, p, t)


for key, (i, l, r, profile) in proposals.items():
    if i == 9 and not tie_test:
        continue
    strip(edge(i), l, r, profile, "Pavers" if key == "NE" else "Paving")
# Bring the upper approach to the low wall between the outside corner and the fork.
strip(
    edge(0),
    -1.43,
    -0.1,
    [(4.61, 37.82, 37.85), (6, 37.818, 37.84), (8.7, 37.744, 37.76)],
    "Pavers",
)
# Low parapet at the end of the upper approach, extent only a proposal.
box3("Brick", 10.78, 4.32, 35.4, 11.12, 9.14, 38.62)
box3("Stone", 10.755, 4.295, 38.62, 11.145, 9.165, 38.685)
box3("Brick", 9.39, 4.32, 36, 10.78, 4.64, 38.62)
box3("Stone", 9.39, 4.295, 38.62, 10.755, 4.665, 38.685)
write(".work/Ties.glb" if tie_test else "previews/StudyGround.glb", "STUDY")
