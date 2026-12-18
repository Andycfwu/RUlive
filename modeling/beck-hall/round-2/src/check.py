"""Reread the delivered GLB. All tests below use stored coordinates."""

from contact import *
from plots import overlay, sections
from io import BytesIO
from PIL import Image
import sqlite3, pyproj
from pyproj.transformer import TransformerGroup
import importlib.metadata as meta
import platform

print(
    "Python",
    platform.python_version(),
    [
        (k, meta.version(k))
        for k in (
            "numpy",
            "scipy",
            "shapely",
            "rasterio",
            "pillow",
            "laspy",
            "lazrs",
            "fonttools",
            "pyproj",
        )
    ],
)
pyproj.datadir.append_data_dir(str(TOP / "phase-1a/cache"))
tr = TransformerGroup(3424, 6526, always_xy=True)
assert tr.best_available
raw = json.load(open(TOP / "phase-1a/sources/LIV.json"))


def source(num):
    (f,) = [r for r in raw["features"] if r["attributes"]["BldgNum"] == num]
    if num == 4145:
        print(f["attributes"])
        assert f["attributes"]["BldgAddr"] == "99 Avenue E"
    (ring,) = f["geometry"]["rings"]
    return np.array(tr.transformers[0].transform(*np.array(ring).T)).T


db = sqlite3.connect(
    "file:" + str(TOP / "phase-1a/results/plaza.gpkg") + "?mode=ro", uri=True
)
(wkb,) = db.execute(
    "select geom from Rutgers_footprints where building_id=4178"
).fetchone()
b = sh.from_wkb(wkb[8 + [0, 32, 48, 48, 64][(wkb[3] >> 1) & 7] :])
dist = b.hausdorff_distance(Polygon(source(4178)))
off = np.linalg.norm(source(4145) - en, axis=1).max()
print("4178 Hausdorff / max 4145 ring delta m", dist, off)
assert dist < 1e-5 and off < 1e-6
print("Area and bounds", plan.area, Polygon(en).bounds, "U,V", B)
path = ROOT / "model.glb"
binary = path.read_bytes()
size = struct.unpack_from("<I", binary, 12)[0]
doc = json.loads(binary[20 : 20 + size])
assert doc["scenes"] == [{"nodes": [0]}] and doc["nodes"][0]["name"] == "RUL_BECK"
assert not set(doc) & {"cameras", "animations", "extensions", "skins"}
assert all(
    not set(n) & {"translation", "scale", "matrix", "rotation"} for n in doc["nodes"]
)
assert all(
    n["name"].startswith("RUL_BECK_")
    for n in doc["nodes"][1:] + doc["meshes"] + doc["materials"] + doc["images"]
)
assert not any("uri" in a for a in doc["buffers"] + doc["images"])


def buf(a):
    vv = doc["bufferViews"][a]
    start = 28 + size + vv["byteOffset"]
    return binary[start : start + vv["byteLength"]]


for im in doc["images"]:
    raw = buf(im["bufferView"])
    assert raw == (ROOT / "src" / im["name"][9:]).read_bytes()
    p = Image.open(BytesIO(raw))
    print(im["name"], p.size)
    assert max(p.size) <= 2048
    p.verify()


def attr(i):
    a = doc["accessors"][i]
    return np.frombuffer(
        buf(a["bufferView"]), dtype="<u4" if a["componentType"] == 5125 else "<f4"
    ).reshape(a["count"], -1)


prims = [p for m in doc["meshes"] for p in m["primitives"]]
for p in prims:
    a = p["attributes"]
    idx = attr(p["indices"]).reshape(-1, 3)
    t = attr(a["POSITION"]).astype(float)[idx]
    n = attr(a["NORMAL"])[idx[:, 0]]
    assert abs(np.linalg.norm(n, axis=1) - 1).max() < 0.00001
    assert (
        np.sum(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]) * n, axis=1) > 0
    ).all()
mesh = list(read(path, lambda n: True))
ts = np.concatenate([a for _, _, a in mesh])
allv = ts.reshape(-1, 3)
assert len(ts) < 100000 and len(binary) < 10 * 1024**2
print(
    "Triangles, bytes, meshes, primitives, materials",
    len(ts),
    len(binary),
    len(doc["meshes"]),
    len(prims),
    len(doc["materials"]),
)
print(
    "Model UVH bounds", allv.min(0), allv.max(0), "glTF spans", np.ptp(gl(allv), axis=0)
)
polys = []
for k, (expected, h) in regions.items():
    (a,) = [t for n, m, t in mesh if n == "RUL_BECK_" + k and m == "RUL_BECK_Roof"]
    poly = sh.union_all([Polygon(f[:, :2]) for f in a])
    polys.append(poly)
    r = next(x for x in levels if x["id"] == k)
    samples = uv(xy([q for q in cells if q["patch"] == k]))
    hits = sh.contains_xy(poly, *samples.T)
    pt = uv([float(r["example_E"]), float(r["example_N"])])
    assert sh.contains_xy(poly, *pt)
    assert (
        abs(a[:, :, 2] - h).max() < 2e-5 and poly.hausdorff_distance(expected) < 0.0001
    )
    print(
        k,
        "roof sample",
        r["example_E"],
        r["example_N"],
        a[0, 0, 2],
        "mapped support",
        hits.sum(),
        len(hits),
        "area",
        poly.area,
    )
print("Roof union deviation", sh.union_all(polys).hausdorff_distance(plan))
for i, h in [(12, SE), (20, NW)]:
    pt = np.r_[v[i], h]
    pt1 = allv[np.argmin(np.linalg.norm(allv - pt, axis=1))]
    err = np.linalg.norm(pt1[:2] - pt[:2])
    assert err < 0.0001 and abs(pt1[2] - h) < 0.00001
    print(
        i,
        "E/N",
        en[i],
        "actual E/N",
        grid(pt1[:2]),
        "glTF",
        gl([pt1])[0],
        "delta m",
        err,
    )
overlay(polys)
sections()
master = Site(actual())
survey = Site(trial())
print("Master SHA256", sha(MASTER))
results = []
for dist in ("1", "3.5"):
    diffs = []
    for r in checks:
        if r["offset_m"] != dist:
            continue
        pt = uv([float(r["sample_E"]), float(r["sample_N"])])
        z, n = master.hit(pt)
        assert (z is not None) == bool(r["master_H"])
        if z is not None:
            diffs.append(abs(z - float(r["master_H"])))
            assert r["master_mesh"] == n
        h = r["near_H" if dist == "1" else "far_H"]
        results.append(
            [
                r["v1"],
                r["along_m"],
                dist,
                r["sample_E"],
                r["sample_N"],
                n,
                round(z, 6) if z is not None else "",
                h,
                round(z - float(h), 5) if z is not None and h else "",
            ]
        )
    print(dist, "m hits", len(diffs), "of 93 max delta", max(diffs))
    assert len(diffs) == 31 and max(diffs) < 0.00002
table(
    "stations.csv",
    "edge along_m offset_m E N mesh master_H local_window_H difference_m",
    results,
)
# Ramp or stair limits are master proposals. Missing evidence remains empty.
ties = []
near = cKDTree(ground[:, :2])


def tie(k, n, pt, h, source, certainty):
    z, m = master.hit(pt)
    dist, i = near.query(pt)
    ties.append(
        [
            k,
            n,
            *grid(pt).round(6),
            round(h, 4) if h is not None else "",
            source,
            certainty,
            m,
            round(z, 5) if z is not None else "",
            round(dist, 3),
            ground[i, 2],
        ]
    )


study = Site(
    (n, t)
    for n, m, tt in read(ROOT / ".work/Ties.glb", lambda k: True)
    for t in tt
    if Polygon(t[:, :2]).area > 0.0001
)
for key, (i, l, r, h, a, b, D) in entries.items():
    w = edge(i)
    tested = mesh if i==0 else list(read(ROOT/"previews/NotchStudy.glb",lambda n: True))
    print("Candidate" if i==0 else "Notch study ONLY")
    (A,) = [t for n, m, t in tested if n == "RUL_BECK_Landing" + key]
    cap = A[A[:, :, 2].min(axis=1) > h - 0.00001]
    assert len(cap) == 2 and abs(cap[:, :, 2] - h).max() < 0.00001
    poly = sh.union_all([Polygon(q[:, :2]) for q in cap])
    assert (
        poly.hausdorff_distance(
            Polygon([w.pos(x, d) for x, d in [(a, -0.28), (a, D), (b, D), (b, -0.28)]])
        )
        < 0.00005
    )
    print(key, "landing m2", poly.area, "top", cap[0, 0, 2])
    pts = ground[sh.contains_xy(poly, *ground[:, :2].T)]
    print(
        key, "observed ground cell centers in landing", len(pts), "heights", pts[:, 2]
    )
    if len(pts):
        assert pts[:, 2].max() < h
    for method, site in [("Master", master), ("survey interpolation only", survey)]:
        (z, x, y), cov = site.stats(poly)
        if z is not None:
            assert h > z
        print(
            key,
            method,
            "coverage",
            round(cov, 6),
            "highest",
            z,
            "min clearance m",
            None if z is None else h - z,
        )
    delta = np.array(
        [h - study.hit(w.pos(s, D + 0.005))[0] for s in np.linspace(a, b, 81)]
    )
    print(
        key, "illustrative approach to landing rise range m", delta.min(), delta.max()
    )
    assert 0 < delta.min() and delta.max() < 0.025
    # Full-width prism, excluding the jamb and hardware setback. Test through the path to 2.4 m.
    for label, T in [
        ("model", np.concatenate([t for _,_,t in tested])),
        ("master surfaces", np.array(master.faces)),
        ("raw class 2 TIN", np.array(survey.faces)),
        ("study surface", np.array(study.faces)),
    ]:
        rel = T[:, :, :2] - w.p
        boxtri = np.stack([rel @ w.x, rel @ w.d, T[:, :, 2] - h], axis=2)
        ids = (
            (boxtri.min(1) < [r - 0.09, 2.4, 2.10])
            & (boxtri.max(1) > [l + 0.09, 0.041, 0.025])
        ).all(1)
        assert not ids.any(), (label, key, boxtri[ids][0])
    print(
        key,
        "clear approach width",
        r - l - 0.18,
        "depth",
        2.4 - 0.041,
        "tested top",
        h + 2.10,
    )
    source = "P04 P10 / F000" if i == 0 else "F009 jog / P06 bearing unknown"
    for label, s in [("jamb_L", l), ("sill_center", (l + r) / 2), ("jamb_R", r)]:
        tie(key, label, w.pos(s, -0.149), h, source, "estimated-low")
    for label, s in [("L", a), ("R", b)]:
        tie(key, "landing_" + label, w.pos(s, D), h, source, "estimated-low")
        tie(key, "back_" + label, w.pos(s, -0.28), h, source, "estimated-low")
        tie(
            key,
            "support_base_" + label,
            w.pos(s, D),
            h - 0.6,
            "buried landing body",
            "assumed",
        )
    if i == 0:
        for label, s in [("L", 1.056), ("R", 9.35)]:
            tie(
                key,
                "fascia_bearing_" + label,
                w.pos(s, 0),
                40.52,
                "P10 / wall bearing assumed",
                "low",
            )
for k, (i, l, r, profile) in proposals.items():
    for d, h, H in profile:
        for s, z, lr in [(l, h, "L"), (r, H, "R")]:
            tie(
                k,
                "pave_" + lr + "_" + str(d),
                edge(i).pos(s, d),
                z,
                "preview only / local windows",
                "low",
            )
for i, p in enumerate([(9.39, 4.48), (10.95, 4.48), (10.95, 9.14)]):
    tie("NE", "cap_" + str(i), p, 38.685, "P10 and walk / position estimated", "low")
for i, s in [
    (2, 1.315),
    (2, 3.945),
    (11, 1.355),
    (11, 6.774),
    (19, 7.052),
    (19, 12.694),
]:
    row = next(r for r in obs if r["v1"] == str(i) and float(r["along_m"]) == s)
    tie(
        "F%03d" % i,
        "grade_break_" + str(s),
        edge(i).pos(edge(i).l - s, 1),
        float(row["near_H"]),
        "near window / edge transition to resolve",
        "medium",
    )
for i, s in [(0, 1.02), (0, 8.36), (9, 0.05), (9, 1.79)]:
    tie(
        "F%03d" % i,
        "rail_or_step_check",
        edge(i).pos(s, 1.5),
        None,
        "limits for field review only / no elevation",
        "unknown",
    )
prior = rows(ROOT.parent/"round-1/ties.csv")
assert len(prior)==len(ties)
for line,r in zip(ties,prior):
    assert [str(v) for v in line] == list(r.values())
    line.append("notch study only" if line[0]=="SE" else "master review" if line[0].startswith("F") or line[1].startswith(("pave","cap")) else "candidate")
print("R1 tie rows reproduced",len(prior))
tie("NE","metal_top",edge(0).pos(5.23,0),37.908,"formed sill high point","estimated-low")
ties[-1].append("candidate")
table(
    "ties.csv",
    "zone control E N proposed_NAVD88_m basis confidence master_mesh master_H nearest_class2_m nearest_class2_H scope",
    ties,
)
for key, (p, h) in regions.items():
    sample = uv(xy([r for r in cells if r["patch"] == key]))
    print(key, "outside GIS", sum(~sh.contains_xy(plan, *sample.T)))
    if key == "R03":
        fas = Polygon(
            [
                edge(0).pos(x, d)
                for x, d in [(1.056, 0), (1.056, 1.54), (9.35, 1.54), (9.35, 0)]
            ]
        )
        print(key, "in fascia projection", sum(sh.contains_xy(fas, *sample.T)))
print("Candidate SHA256", sha(path))
