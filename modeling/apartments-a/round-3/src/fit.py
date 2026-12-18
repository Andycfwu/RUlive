"""Exact triangle clipping plus independent station checks on the delivered asset."""

from contact import *
from apron import SLABS, FEET
from collections import defaultdict

out = Path(".")
assert (
    hashlib.sha256(MASTER.read_bytes()).hexdigest()
    == "f9cd2878b800ef15d0b4406120c8efacf87cfcde1bd9ab72e922c75f8f71de05"
), "master reference changed"


def report(name, header):
    w = csv.writer(open(out / name, "w", newline=""))
    w.writerow(header.split())
    return w


def en(x, y):
    return ["%.5f" % t for t in np.array([x, y]) @ R + O]


def model(fn):
    parts = defaultdict(list)
    for name, m, t in load(fn, lambda n: True):
        parts[name[6:]].append(t)
    return {k: np.concatenate(v) for k, v in parts.items()}


new = model(out / "model.glb")
old = model("../model.glb")
for k in ["Landing", "Transitions", "Thresholds", "Supports", "RoofPlant"] + [
    a[0] for a in SLABS
]:
    assert np.array_equal(new[k], old[k]), k
for k in ["SouthBridge", "NorthBridge", "Lantern", "Clock"]:
    assert np.allclose(
        new[k].reshape(-1, 3).min(0), old[k].reshape(-1, 3).min(0)
    ) and np.allclose(new[k].reshape(-1, 3).max(0), old[k].reshape(-1, 3).max(0)), k
assert np.array_equal(new["Timepiece"][:312], old["Timepiece"][:312])
print(
    "Unchanged landing, step solids, rail plates, supports, plant, tower and bridge bounds, clock marker anchors"
)
audit = []
for v in [-93.0, -91.4, -72.95, -71.98]:
    z, n = grade(-122, v)
    assert n == "Paths / A covered walks"
    audit.append(dict(id="A", where="Under bridge", v=str(v), grade=z, delta=39.85 - z))
w = report(
    "contact.csv",
    "part samples min_clearance_m worst_U worst_V E N grade_m top_m ground max_overlap_m",
)
stations = report("sections.csv", "part u v E N site_NAVD88 top_NAVD88 exposure_m")


def check(label, p, h, ns):
    z, x, y, siteName = max(extrema(p))
    margin = h - z
    print(label, "min clearance mm", round(margin * 1000, 2), "samples", ns)
    w.writerow(
        [
            label,
            ns,
            round(margin, 6),
            round(x, 5),
            round(y, 5),
            *en(x, y),
            round(z, 6),
            round(h, 6),
            siteName,
            max(0, -margin),
        ]
    )
    assert margin > 0.001
    return margin


for label, x, y, X, Y, h in SLABS:
    a = new[label]
    top = a[a[:, :, 2].min(1) > h - 0.00001]
    assert len(top) == 2 and abs(top[:, :, 2] - h).max() < 0.00001
    poly = sh.union_all([Polygon(t[:, :2]) for t in top])
    assert poly.hausdorff_distance(box(x, y, X, Y)) < 0.00002
    assert abs(a[:, :, 2].min() - 34.9) < 0.00001
    n = 0
    for u in np.linspace(x + 0.00002, X - 0.00002, math.ceil((X - x) / 0.10) + 1):
        for v in np.linspace(y + 0.00002, Y - 0.00002, math.ceil((Y - y) / 0.10) + 1):
            if label == "Landing" and min(u - x, X - u, v - y, Y - v) > 0.001:
                continue
            z, _ = grade(u, v)
            n += 1
            assert 34.9 < z < top[0, 0, 2] and poly.covers(sh.Point(u, v))
            if min(u - x, X - u, v - y, Y - v) < 0.001:
                stations.writerow(
                    [
                        label,
                        round(u, 5),
                        round(v, 5),
                        *en(u, v),
                        round(z, 5),
                        h,
                        round(h - z, 5),
                    ]
                )
    check(label, poly, top[0, 0, 2], n)
# Trim including nosings, and the metal rail bases.
t = new["Thresholds"]
print(
    "Trim minimum mm",
    round(
        1000
        * min(
            q[:, 2].min() - max(extrema(Polygon(q[:, :2])))[0]
            for q in t
            if Polygon(q[:, :2]).area > 1e-7
        ),
        2,
    ),
)
for x, y, z in FEET:
    a = new["Transitions"]
    pts = a.reshape(-1, 3)
    foot = pts[np.linalg.norm(pts[:, :2] - [x, y], axis=1) < 0.09]
    assert abs(foot[:, 2].min() - z) < 0.00001
    check("Rail base", sh.MultiPoint(foot[:, :2]).convex_hull, z, 1)
# Rear long edge and toe of front at 5 cm intervals.
for x in [-130, -108.59]:
    level = 35.63 if x == -130 else 35.44
    d = [level - grade(x, v)[0] for v in np.linspace(-89.8, -74.35, 310)]
    print("Edge U", x, "exposed height m", round(min(d), 5), round(max(d), 5))
paths = {"SW": (-94.10, -90.65), "NE": (-73.54, -71.75)}
ties = report("paving.csv", "strip station boundary u v E N match_NAVD88 surface")
alltri = np.concatenate(list(new.values()))
for strip, (v, V) in paths.items():
    region = box(-132, v, -108.5, V)
    # Test full clear path against candidate geometry, including column and canopy edges.
    mask = (
        (alltri.max(1) > [-132, v, 35]) & (alltri.min(1) < [-108.5, V, 39.851])
    ).all(1)
    near = alltri[mask]
    assert near[:, :, 2].min() > 39.84
    spans = sh.union_all(
        [Polygon(t[:, :2]) for t in near if Polygon(t[:, :2]).area > 1e-8]
    ).intersection(region)
    high, x, y, n = max(extrema(spans))
    print(
        strip,
        "clear width",
        round(V - v, 3),
        "minimum headroom m",
        round(near[:, :, 2].min() - high, 6),
        "at",
        x,
        y,
        "grade",
        high,
    )
    for i, u in enumerate(
        [
            -132,
            -130,
            -128,
            -126,
            -124.3,
            -122,
            -119.45,
            -118,
            -116,
            -114,
            -112,
            -110,
            -109,
            -108.5,
        ]
    ):
        for k, b in [("lowV", v), ("center", (v + V) / 2), ("highV", V)]:
            h, n = grade(u, b)
            ties.writerow([strip, i, k, u, round(b, 5), *en(u, b), round(h, 5), n])
    for row in audit:
        if (
            row["id"] == "A"
            and row["where"] == "Under bridge"
            and v < float(row["v"]) < V
        ):
            print("probe", row["v"], row["grade"], row["delta"])
# Perimeter of the stepped foundation. At the edges of the shared walk,
# keep both adjoining surface names and the outer vertical reveal.
from shapely.geometry.polygon import orient

outline = orient(sh.union_all([box(x, y, X, Y) for _, x, y, X, Y, _ in SLABS]))
edgefile = report(
    "joints.csv", "station edge u v E N surface match_NAVD88 slab_top exposed_m"
)
points = list(outline.exterior.coords)
mins = {}
maxs = {}
j = 0
for a, b in zip(points, points[1:]):
    delta = np.subtract(b, a)
    outvec = np.array([delta[1], -delta[0]]) / np.linalg.norm(delta)
    side = ["rear", "SW", "front", "NE"][
        int(np.argmax([-outvec[0], -outvec[1], outvec[0], outvec[1]]))
    ]
    for angle in np.linspace(0, 1, 1 + math.ceil(math.dist(a, b) / 0.05)):
        u, v = a + angle * delta
        z, n = grade(u, v)
        x0, y0 = np.array([u, v]) - 0.0001 * outvec
        h = max(
            h
            for _, x, y, X, Y, h in SLABS
            if x - 1e-7 <= x0 <= X + 1e-7 and y - 1e-7 <= y0 <= Y + 1e-7
        )
        edgefile.writerow(
            [
                j,
                side,
                round(u, 5),
                round(v, 5),
                *en(u, v),
                n,
                round(z, 5),
                h,
                round(h - z, 5),
            ]
        )
        mins[side] = min(mins.get(side, 10), h - z)
        maxs[side] = max(maxs.get(side, 0), h - z)
        j += 1
for side in mins:
    print(side, "outer face range m", round(mins[side], 5), round(maxs[side], 5))
print("Original master SHA256", hashlib.sha256(MASTER.read_bytes()).hexdigest())
print("Candidate SHA256", hashlib.sha256((out / "model.glb").read_bytes()).hexdigest())
assert (
    hashlib.sha256(Path("../model.glb").read_bytes()).hexdigest()
    == json.loads(Path("../../../master-round-2/assets/export.json").read_text())["A"][
        "sha256"
    ]
)
