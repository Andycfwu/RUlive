"""Generate site geometry in the street frame, preserving elevations in NAVD88 m."""

import csv
import math
import pickle
from collections import defaultdict
from pathlib import Path

import numpy as np
import pyogrio
import rasterio
import shapely as sh
from scipy import ndimage as ndi
from shapely.affinity import affine_transform
from shapely.geometry import LineString, box

ROOT = Path(__file__).resolve().parent.parent
B = ROOT / "build"
B.mkdir(exist_ok=True)
DATA = ROOT.parent / "phase-1a"


def records(path):
    with open(path) as f:
        return list(csv.DictReader(f))


# origin for the study grid and the site frame
a = math.radians(36.4)
cs, sn = math.cos(a), math.sin(a)
rot = np.array([[cs, sn], [-sn, cs]])
base = np.array([155300.0, 187845.0])
origin = np.array([155235.0, 187849.0])


def uv(p):
    return (np.asarray(p) - base) @ rot


def en(p):
    return np.asarray(p) @ rot.T + base


def local(p):
    return en(p) - origin


def to_uv(g):
    return affine_transform(g, [cs, -sn, sn, cs, *(-base @ rot)])


def layer(k):
    f = "results/plaza" if k == "Rutgers_footprints" else "ground/ground"
    m, _, w, props = pyogrio.raw.read(DATA / (f + ".gpkg"), layer=k)
    assert m["crs"] == "EPSG:6526"
    return [(to_uv(g), dict(zip(m["fields"], r))) for g, r in zip(sh.from_wkb(w), zip(*props))]


blocks = {d["block"]: g for g, d in layer("Rutgers_footprints")}
levels = [0] + [float(d["roof_navd88_m"]) for d in records(DATA / "results/roof_sections.csv")]
F = to_uv(box(155070, 187700, 155510, 187972))
# Each named item becomes an independently editable mesh with one or more materials.
meshes = defaultdict(lambda: defaultdict(lambda: [[], []]))


def add(group, mat, verts, faces):
    vs, fs = meshes[group][mat]
    i = len(vs)
    vs.extend(verts)
    fs.extend(tuple(i + n for n in face) for face in faces)


def panel(g, m, vs):
    add(g, m, vs, [range(len(vs))])


cube_faces = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def cuboid(g, m, x1, y1, z1, x2, y2, z2):
    assert x2 > x1 and y2 > y1 and z2 > z1, (g, x1, y1, z1, x2, y2, z2)
    add(
        g,
        m,
        [(x, y, z) for z in [z1, z2] for x, y in [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]],
        cube_faces,
    )


def beam(g, m, p, q, w, h=None):
    p = np.array(p)
    q = np.array(q)
    t = q - p
    t = t / np.linalg.norm(t)
    v = np.cross([0, 0, 1] if abs(t[2]) < 0.99 else [1, 0, 0], t)
    v /= np.linalg.norm(v)
    u = np.cross(t, v) * (h or w) / 2
    v *= w / 2
    add(g, m, [pt + off for pt in (p, q) for off in (-u - v, v - u, v + u, u - v)], cube_faces)


def rod(g, m, p, q, r, n=8, tip=None):
    p = np.array(p)
    q = np.array(q)
    t = q - p
    t = t / np.linalg.norm(t)
    v = np.cross([0, 0, 1] if abs(t[2]) < 0.99 else [1, 0, 0], t)
    v /= np.linalg.norm(v)
    u = np.cross(t, v)
    sides = [math.cos(2 * math.pi * j / n) * v + math.sin(2 * math.pi * j / n) * u for j in range(n)]
    add(
        g,
        m,
        [pt + d * rad for pt, rad in [(p, r), (q, r if tip is None else tip)] for d in sides],
        [list(reversed(range(n))), range(n, n * 2)]
        + [(j, (j + 1) % n, (j + 1) % n + n, j + n) for j in range(n)],
    )


def part(g):
    if g.is_empty:
        return
    if g.geom_type == "Polygon":
        if g.area > 0.00001:
            yield sh.orient_polygons(g)
    elif hasattr(g, "geoms"):
        for p in g.geoms:
            yield from part(p)


def surface(g, m, geom, h):
    for p in part(geom):
        ts = sh.get_parts(sh.constrained_delaunay_triangles(p))
        pts = sh.get_coordinates(sh.orient_polygons(ts)).reshape(-1, 4, 2)[:, :3, :].reshape(-1, 2)
        heights = h(pts) if callable(h) else np.full(len(pts), h)
        vs = np.column_stack((pts, heights))
        add(g, m, vs, [range(i, i + 3) for i in range(0, len(vs), 3)])


def prism(g, m, geom, z0, z1):
    for p in part(geom):
        surface(g, m, p, z1)
        for tri in sh.get_parts(sh.constrained_delaunay_triangles(p)):
            panel(g, m, [(x, y, z0) for x, y in sh.orient_polygons(tri).exterior.coords[:3][::-1]])
        for loop in [p.exterior, *p.interiors]:
            for a, b in zip(loop.coords, loop.coords[1:]):
                panel(g, m, [(*a, z0), (*b, z0), (*b, z1), (*a, z1)])


def union(gs):
    return sh.union_all([sh.set_precision(sh.make_valid(g), 0.005) for g in gs])


def flat(g):
    return sh.set_precision(g, 0)


def clip(g):
    return flat(g).intersection(F)


def union_layer(k):
    return union(g for g, d in layer(k))


# Gap-fill only for the visualization, with smoothing confined to short distances.
with rasterio.open(DATA / "results/ground_navd88_m.tif") as src:
    dtm = src.read(1).astype(float)
    upper = np.array([src.bounds.left + 0.5, src.bounds.top - 0.5])
valid = (dtm > 30) & (dtm < 44)
dtm = dtm[tuple(ndi.distance_transform_edt(~valid, return_distances=False, return_indices=True))]
dtm = ndi.gaussian_filter(ndi.median_filter(dtm, 3), 1.35)


def elev(pts):
    e, n = (en(pts) - upper).T
    return ndi.map_coordinates(dtm, [-n, e], order=1, mode="nearest")


def Z(x, y):
    return float(elev([[x, y]])[0])


def segments(g):
    for p in part(g):
        for ring in [p.exterior, *p.interiors]:
            cc = np.array(sh.segmentize(ring, 1.35).coords)
            yield cc


def edge(g, m, poly, top, bottom):
    for cc in segments(poly):
        zt = top(cc)
        zb = bottom(cc)
        verts = [(*xy, z) for xy, z in zip(cc, zt)] + [(*xy, z) for xy, z in zip(cc, zb)]
        n = len(cc)
        add(g, m, verts, [(i + n, i + 1 + n, i + 1, i) for i in range(n - 1)])


roads = union_layer("roads")
walks = union_layer("walks") - roads
gardens = union_layer("landscape") - roads - walks
parking = (
    union(g for g, d in layer("ru_parking") if "913" not in d["name"] and "911" not in d["name"])
    - roads
    - walks
    - gardens
)
paint = layer("crosswalks")


# The road surface is lowered relative to a smoothed mixed pavement / curb sample.
def road_z(p):
    return elev(p) - 0.045


def walk_z(p):
    return elev(p) + 0.058


def sheet(group, mat, geom, h, step=3.0):
    # Break up large polygons to follow local grade, including at concave corners.
    s = clip(geom)
    l, b, r, t = s.bounds
    xx, yy = np.meshgrid(
        np.arange(math.floor(l / step) * step, r, step),
        np.arange(math.floor(b / step) * step, t, step),
    )
    cells = sh.box(xx.ravel(), yy.ravel(), xx.ravel() + step, yy.ravel() + step)
    sh.prepare(s)
    cells = cells[sh.intersects(s, cells)]
    # Clip only at transitions to another ground cover.
    inside = sh.covers(s, cells)
    tiles = cells[inside]
    if len(tiles):
        q = sh.get_coordinates(sh.orient_polygons(tiles)).reshape(-1, 5, 2)[:, :4].reshape(-1, 2)
        add(group, mat, np.c_[q, h(q)], [(i, i + 1, i + 2, i + 3) for i in range(0, len(q), 4)])
    boundary = sh.get_parts(sh.make_valid(sh.intersection(cells[~inside], s)))
    polys = boundary[sh.get_type_id(boundary) == 3]
    if len(polys):
        ts = sh.get_parts(sh.constrained_delaunay_triangles(polys))
        ts = ts[sh.area(ts) > 1e-7]
        pts = sh.get_coordinates(sh.orient_polygons(ts)).reshape(-1, 4, 2)[:, :3, :].reshape(-1, 2)
        add(group, mat, np.c_[pts, h(pts)], [(i, i + 1, i + 2) for i in range(0, len(pts), 3)])


def stripes(p, diag=False):
    cr = np.array(p.minimum_rotated_rectangle.exterior.coords)
    ds = np.diff(cr, axis=0)
    widths = np.linalg.norm(ds, axis=1)
    v = ds[np.argmax(widths)] / widths.max()
    n = np.array([-v[1], v[0]])
    if diag:
        v = (v + n) * 0.7071
        n = np.array([-v[1], v[0]])
    center = np.array(p.centroid.coords[0])
    for t in np.arange(-12, 13) * (0.82 if diag else 0.86):
        u = center + v * t
        yield (
            LineString([u - n * 13, u + n * 13])
            .buffer(0.077 if diag else 0.165, cap_style=2)
            .intersection(p)
        )


def segment_parking():
    for n, (l, r, y0, y1, pitch) in enumerate(
        [
            (-38, 48, -30.5, -28, 6.7),
            (-33, 48, -18.6, -16, 6.7),
            (95, 122, -30.4, -28.2, 6.7),
            (95, 121, -18.65, -16.1, 6.5),
            (137, 190, -18.6, -16, 6.6),
            (168, 207, -30.5, -28.15, 6.6),
            (85, 201, 82.9, 88.4, 2.8),
            (85, 200, 95.4, 100.7, 2.8),
            (-8, 53, 62.2, 67.5, 2.8),
            (85, 146, 62.2, 67.4, 2.8),
            (-127, -80, 37.5, 42, 2.8),
        ]
    ):
        for u in np.arange(l, r, pitch):
            yield box(u, y0, u + 0.09, y1)
    for l, r, s, t, pitch in [
        (-72.75, -70.35, -126, -53, 6.6),
        (-60.6, -58.2, -180, -146, 6.6),
        (-190, -185, -106, -10, 2.8),
        (-181, -176, -108, -8, 2.8),
        (-170, -165, -115, 38, 2.8),
        (-200, -195, -107, -10, 2.8),
    ]:
        for v in np.arange(s, t, pitch):
            yield box(l, v, r, v + 0.085)


def site():
    from court_grades import MASK

    # The dedicated courtyard meshes replace this part of the smoothed surface.
    site_walks = walks - MASK
    site_beds = gardens - MASK
    background = sh.set_precision(F, 0.005) - union([roads, walks, gardens, parking])
    sheet("Terrain / Unclassified ground", "Meadow", background - MASK, elev, 4)
    sheet("Terrain / Planting and lawns", "Lawn", site_beds, elev)
    sheet("Terrain / Lot aprons", "Lot", parking, road_z)
    sheet("Streets / Pavement", "Road", roads, road_z, 2)
    sheet("Paths / Walks and forecourts", "Walk", site_walks, walk_z, 2)
    # Edge bands connect neighboring meshes and allow for local sampling differences.
    for shape, height, key, material in [
        (F, elev, "Terrain / Cut edge", "Plinth"),
        (roads, road_z, "Streets / Road edges", "Road"),
        (parking, road_z, "Terrain / Lot edges", "Lot"),
        (site_walks, walk_z, "Paths / Paving edges", "Curb"),
        (site_beds, elev, "Terrain / Bed edges", "Lawn"),
        (background, elev, "Terrain / Plot edges", "Meadow"),
    ]:
        edge(
            key,
            material,
            clip(shape),
            height,
            lambda p, shape=shape: np.full(len(p), 29.6) if shape is F else elev(p) - 0.17,
        )
    prism("Terrain / Datum", "Plinth", F, 29.2, 29.65)
    # Raised curbs stop at mapped crosswalks. Missing ramp detail is provisional.
    curb = roads.buffer(0.16, join_style=2) - roads
    curb = curb.intersection(walks.buffer(0.22)).difference(union(p.buffer(0.35) for p, d in paint))
    sheet("Streets / Curbs", "Curb", curb, lambda p: elev(p) + 0.076, 1.6)
    edge("Streets / Curbs", "Curb", clip(curb), lambda p: elev(p) + 0.076, lambda p: elev(p) - 0.08)
    for idx, (p, d) in enumerate(paint):
        strips = union(stripes(p, d["marking"] != "striped"))
        for g, offset in [
            (strips & (roads | parking), -0.026),
            (strips - walks - roads - parking, 0.018),
            (strips & walks, 0.074),
        ]:
            if g.area > 0.01:
                sheet(
                    "Streets / Crossings", "Paint", g, lambda p, offset=offset: elev(p) + offset, 1.25
                )
    lines = [g.buffer(0.062, cap_style=2) for g, d in layer("markings")]
    for shift in [-0.095, 0.095]:
        lines.extend(
            [
                box(-65.56 + shift, -222, -65.49 + shift, 108),
                box(-60, -23.46 + shift, 211, -23.39 + shift),
            ]
        )
    stripe = union(lines) - (union(p.buffer(0.65) for p, d in paint) | box(-72, -29, -55, -17))
    sheet("Streets / Lane markings", "Paint", stripe & roads, lambda p: elev(p) - 0.024, 1.45)
    parks = union(segment_parking()) & (roads | parking)
    sheet("Streets / Parking guides", "Paint", parks, lambda p: elev(p) - 0.025, 1.5)
    for k, p in blocks.items():
        sheet("Footprints / " + k, "Print", p, lambda p: elev(p) + 0.16, 2)


def dump(filename):
    # Weld matching vertices within a single item while retaining sharp face normals.
    built = {}
    for key, mats in meshes.items():
        vs = []
        fs = []
        ms = []
        index = {}
        for mat, (coords, faces) in mats.items():
            if not coords:
                continue
            pts = np.asarray(coords, dtype=float)
            pts[:, :2] = local(pts[:, :2])
            pts[:, 2] -= 35
            assert np.isfinite(pts).all(), key
            remap = []
            for p in np.around(pts, 5).tolist():
                t = tuple(p)
                if t not in index:
                    index[t] = len(vs)
                    vs.append(t)
                remap.append(index[t])
            for f in faces:
                ids = tuple(dict.fromkeys(remap[j] for j in f))
                if len(ids) >= 3:
                    fs.append(ids)
                    ms.append(mat)
        if fs:
            built[key] = (vs, fs, ms)
    print(
        filename,
        len(built),
        sum(len(v[0]) for v in built.values()),
        sum(len(v[1]) for v in built.values()),
    )
    with (B / (filename + ".pickle")).open("wb") as f:
        pickle.dump(built, f, protocol=5)


if __name__ == "__main__":
    site()
    dump("ground")
