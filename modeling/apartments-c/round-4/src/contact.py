"""Verify the exported metal contact lines, independently of the generating stations."""

from hostfit import *
import csv
from collections import defaultdict
from pathlib import Path

probe = [
    r
    for r in csv.DictReader(open("../../../master/audit/grades.csv"))
    if r["id"] == "C" and r["where"].endswith(" rail")
]
assert len(probe) == 18
for r in probe:
    assert (
        abs(surface([[float(r["u"]), float(r["v"])]])[0] - float(r["grade"])) < 0.00003
    )
first = list(triangles("../first/model.glb"))
current = list(triangles("model.glb"))
rows = []
edges = []


def save(file, a):
    with open(file, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=a[0].keys())
        w.writeheader()
        w.writerows(a)


def inspect(pts):
    grade = surface(pts[:, :2])
    assert np.isfinite(grade).all()
    return grade, (pts[:, 2] - grade) * 1000


def between(a, b, n):
    return np.linspace(a, b, n)


for b, key in names.items():
    # First GLB bottom faces. Find the 2m rail, then both 110mm jambs and meeting stile.
    group = key.replace(" ", "")
    T = np.concatenate([t for n, m, t in first if m == "RUL_C_Silver"])
    old = T[(abs(T[:, :, 2] - b) < 0.00001).all(1)]
    [(a, f, g)] = [
        (a, f, g)
        for a, f, g in old
        if abs(np.linalg.norm(f - a) - 2) < 0.0001
        and abs(np.linalg.norm(g - f) - 0.247) < 0.0001
    ]
    origin = (a + f)[:2] / 2
    tangent = (f - a)[:2]
    tangent /= np.linalg.norm(tangent)
    normal = tangent[::-1] * [1, -1]

    def project(v):
        return (v[..., :2] - origin) @ np.stack([tangent, normal], axis=1)

    base = project(old)
    foot = old[
        (abs(base[:, :, 0]).max(1) < 1.046)
        & (abs(base[:, :, 1].max(1) - 0.25) < 0.0001)
    ]
    assert len(foot) == 6
    oldfront = between(a + g - f, g, 401)
    og, od = inspect(oldfront)
    oj = foot.reshape(-1, 3)
    oj = oj[project(oj)[:, 1] > 0.249]
    _, jd = inspect(oj)
    # All bottom edges of the finished shoe. Sample at vertices and quarter spans.
    shoe = np.concatenate([t for n, m, t in current if n == "RUL_C_Shoe_" + group])
    line = shoe[((shoe[:, :, 2] < b + 0.04).sum(1) == 2)]
    assert len(line) == (226 if key == "Access" else 218)
    points = between(line[:, 0, :], line[:, 1, :], 5).transpose(1, 0, 2)
    pos = project(points)
    assert abs(pos[:, :, 0]).max() < 1.0451
    assert np.allclose(
        [pos[:, :, 1].min(), pos[:, :, 1].max()], [0.2, 0.247], atol=0.00005
    )
    bins = defaultdict(list)
    for p, uv in zip(points, pos):
        if np.ptp(uv[:, 0]) < 0.0001 and np.ptp(uv[:, 1]) < 0.0001:
            # Near-vertical edges on the four sides of the joint cut: compare
            # endpoints to their respective surfaces, not the intervening step.
            assert key == "Access" and abs(abs(p[-1, 2] - p[0, 2]) - 0.007) < 0.00001
            p = p[[0, -1]]
        mid = uv.mean(0)
        side = (
            ("left return" if mid[0] < 0 else "right return")
            if np.ptp(uv[:, 1]) > 0.001
            else ("front" if mid[1] > 0.22 else "back")
        )
        bins[side].extend(p)
    assert len(bins) == 4
    for side, pts in bins.items():
        grade, gap = inspect(np.array(pts))
        assert max(abs(gap)) < 1
        for pt, gr, err in zip(pts, grade, gap):
            edges.append(
                dict(
                    door=key,
                    side=side,
                    u=round(pt[0], 6),
                    v=round(pt[1], 6),
                    bottom=round(pt[2], 6),
                    site=round(gr, 6),
                    gap_mm=round(err, 3),
                )
            )
        if side == "front":
            height = grade
            ends = grade[[0, np.argmin(abs(project(np.array(pts))[:, 0])), -1]]
    # Check both exported enamel jamb seats and the two enamel rail undersides against the top.
    frame = np.concatenate(
        [t for n, m, t in current if n == "RUL_C_Door_" + group and m == "RUL_C_Enamel"]
    )
    seat = frame[(abs(frame[:, :, 2] - shoe[:, :, 2].max()) < 0.00001).all(1)]
    assert len(seat) == 8
    assert np.ptp(project(seat)[:, :, 0]) > 2.089
    # Complete outer jamb span. Signed left-to-right fall as viewed from outside.
    err = [r["gap_mm"] for r in edges if r["door"] == key]
    rows.append(
        dict(
            door=key,
            left_m=round(ends[0], 5),
            center_m=round(ends[1], 5),
            right_m=round(ends[2], 5),
            rise_mm=round(1000 * (ends[2] - ends[0]), 2),
            slope_percent=round(100 * (ends[2] - ends[0]) / 2.09, 3),
            range_mm=round(np.ptp(height) * 1000, 2),
            first_rail_min_mm=round(min(od), 2),
            first_rail_max_mm=round(max(od), 2),
            first_jamb_min_mm=round(min(jd), 2),
            first_jamb_max_mm=round(max(jd), 2),
            shoe_min_mm=min(err),
            shoe_max_mm=max(err),
            seat_m=round(seat[0, 0, 2], 4),
        )
    )
save("cross-slope.csv", rows)
save("contact.csv", edges)
