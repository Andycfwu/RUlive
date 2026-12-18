"""Read the delivered GLB independently of Blender. Compare it with the Phase 1 controls."""

import gzip
import hashlib
import json
import struct
from collections import Counter, defaultdict

import numpy as np
import shapely as sh
from scipy.spatial.transform import Rotation
from terrain import (
    DATA,
    ROOT,
    blocks,
    layer,
    origin,
    paint,
    records,
    uv,
)

asset = ROOT / "assets"
raw = (asset / "Livingston-Plaza.glb").read_bytes()
magic, version, size, jlen, kind = struct.unpack_from("<4sIII4s", raw)
assert (magic, version, kind, size) == (b"glTF", 2, b"JSON", len(raw))
doc = json.loads(raw[20 : 20 + jlen])
binlen, kind = struct.unpack_from("<I4s", raw, 20 + jlen)
assert kind == b"BIN\0" and len(raw) == 28 + jlen + binlen


def values(i):
    a = doc["accessors"][i]
    v = doc["bufferViews"][a["bufferView"]]
    dt = {5123: "<u2", 5125: "<u4", 5126: "<f4"}[a["componentType"]]
    width = {"VEC3": 3, "SCALAR": 1}[a["type"]]
    start = 28 + jlen + v.get("byteOffset", 0) + a.get("byteOffset", 0)
    assert "byteStride" not in v or v["byteStride"] == width * np.dtype(dt).itemsize
    return np.frombuffer(raw, dtype=dt, count=width * a["count"], offset=start).reshape(-1, width)


def xyz(p, node):
    q = Rotation.from_quat(node.get("rotation", [0, 0, 0, 1])).apply(p * node.get("scale", [1, 1, 1]))
    q += node.get("translation", [0, 0, 0])
    return np.stack([q[:, 0] + origin[0], -q[:, 2] + origin[1], q[:, 1] + 35], axis=1)


pts = {}
top = defaultdict(list)
bands = defaultdict(set)
count = 0
court_surfaces = defaultdict(list)
for node in doc["nodes"]:
    name = node["name"]
    layer_name = node["extras"]["layer"]
    assert "children" not in node and "matrix" not in node
    if layer_name.startswith("Mass"):
        assert int(node["extras"]["rutgers_id"]) == 4177 + "ABCD".index(layer_name[-1])
    verts = []
    for part_ in doc["meshes"][node["mesh"]]["primitives"]:
        p = xyz(values(part_["attributes"]["POSITION"]), node)
        ids = values(part_["indices"]).reshape(-1, 3)
        assert np.all(np.isfinite(p)) and ids.max() < len(p)
        count += len(ids)
        if layer_name.startswith("Mass"):
            k = layer_name[-1]
            z = p[:, 2].max()
            bands[k].add(round(z, 3))
            tri = p[ids]
            top[k].extend(tri[np.all(abs(tri[:, :, 2] - z) < 0.0001, axis=1), :, :2])
        for block in ("B", "C"):
            if name in [
                f"Terrain / {block} Lawn",
                f"Terrain / {block} Terrace grass",
                f"Terrain / {block} Borders",
                f"Paths / {block} Paving",
                f"Paths / {block} Landings",
            ]:
                q = p.copy()
                q[:, :2] = uv(q[:, :2])
                court_surfaces[block].append(q[ids])
        verts.append(p)
    pts[name] = np.concatenate(verts)


def coordinates(name):
    xy = pts[name]
    return uv(xy[:, :2])


stats = {
    "glb_bytes": size,
    "gzip_bytes": len(gzip.compress(raw, mtime=0)),
    "meshes": len(pts),
    "triangles": count,
    "sha256": hashlib.sha256(raw).hexdigest(),
    "units": "metres",
    "origin": [155235, 187849, 35],
    "buildings": {},
}
bands_src = records(DATA / "results/roof_sections.csv")
for k, g in blocks.items():
    plan = sh.union_all(sh.polygons(uv(np.array(top[k]))))
    diff = plan.symmetric_difference(g).area
    assert diff < 0.01 if k != "A" else diff < 450
    heights = sorted(bands[k])
    assert heights == sorted([float(d["roof_navd88_m"]) for d in bands_src if d["block"] == k])
    xy = coordinates("Footprints / " + k)
    assert sh.dwithin(g, sh.points(xy), 0.001).all()
    stats["buildings"][k] = dict(
        mapped_area_m2=round(g.area, 3),
        model_area_m2=round(plan.area, 3),
        plan_symmetric_difference_m2=round(diff, 4),
        roof_NAVD88_m=heights,
    )
controls = np.array(
    [
        [float(row[k]) for k in ["easting", "northing", "roof_z_m"]]
        for row in records(DATA / "ground/roof_vertices.csv")
    ]
)
v = pts["Shelter / Folded canopy"]
residual = np.linalg.norm(controls[:, None, :] - v[None, :, :], axis=2).min(axis=1)
assert residual.max() < 0.001 and len(residual) == 9
stats["shelter_control_count"] = len(controls)
stats["maximum_shelter_export_error_m"] = round(float(residual.max()), 7)
assert sum(k.startswith("Shelter / Rib ") for k in pts) == 6
cross = coordinates("Streets / Crossings")
matched = sum(int(sh.contains_xy(g.buffer(0.01), *cross.T).any()) for g, d in paint)
assert matched == len(paint)
stats["marking_zones_with_geometry"] = matched
stats["tree_candidates"] = dict(Counter(str(d["quality"]) for p, d in layer("trees")))
from check_courts import check

stats["courtyards"] = check(asset, court_surfaces, pts, uv)
print("Courtyard checks", stats["courtyards"], flush=True)
# Inspect the authoring file after reopening it, including its hidden comparison collection.
import bpy

bpy.ops.wm.open_mainfile(filepath=str(asset / "RuLive-Livingston.blend"), load_ui=False)
scene = bpy.context.scene
assert scene.camera.name == "Plaza" and scene.unit_settings.system == "METRIC"
assert all(name in scene.objects for name in pts)
assert bpy.data.collections["Footprints"].hide_viewport
stats["blender_cameras"] = len([o for o in scene.objects if o.type == "CAMERA"])
stats["renders"] = sorted([p.name for p in (ROOT / "renders").glob("*.png")])
from PIL import Image

for n in stats["renders"]:
    with Image.open(ROOT / "renders" / n) as im:
        assert im.size == (1800, 1130)
        im.verify()
assert len(stats["renders"]) == 18
out = json.dumps(stats, indent=2)
print(out)
(asset / "verification.json").write_text(out + "\n")
