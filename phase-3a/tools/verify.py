"""Read the delivered GLB independently of Blender. Compare it with the Phase 1 controls."""

import gzip
import hashlib
import json
import struct
from collections import Counter, defaultdict
from io import BytesIO

import numpy as np
import shapely as sh
from PIL import Image
from scipy.spatial.transform import Rotation
from surfaces import BASE, BRICK, COPPER, SPECS, TOP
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
    width = {"VEC3": 3, "VEC2": 2, "SCALAR": 1}[a["type"]]
    start = 28 + jlen + v.get("byteOffset", 0) + a.get("byteOffset", 0)
    assert "byteStride" not in v or v["byteStride"] == width * np.dtype(dt).itemsize
    return np.frombuffer(raw, dtype=dt, count=width * a["count"], offset=start).reshape(-1, width)


def xyz(p, node):
    q = Rotation.from_quat(node.get("rotation", [0, 0, 0, 1])).apply(p * node.get("scale", [1, 1, 1]))
    q += node.get("translation", [0, 0, 0])
    return np.stack([q[:, 0] + origin[0], -q[:, 2] + origin[1], q[:, 1] + 35], axis=1)


pts = {}
finishes = defaultdict(list)
maps = {}
joinery = {}
glass_counts = {}
glass_geometry = {}
# Decode each image directly from the binary glTF rather than the source folder.
for mat in doc["materials"]:
    key = mat["name"]
    if key in ("B_ResidentialGlass", "B_ShopGlass", "B_Cap", "B_Silver"):
        pbr = mat["pbrMetallicRoughness"]
        alpha = pbr["baseColorFactor"][3]
        metal = pbr["metallicFactor"]
        rough = pbr["roughnessFactor"]
        if key.endswith("Glass"):
            assert mat["alphaMode"] == "BLEND" and 0.06 < alpha < 0.5 and metal == 0 and rough < 0.2
        else:
            assert 0.48 < metal < 0.8 and 0.25 < rough < 0.5 and alpha == 1
        joinery[key] = {
            "opacity": round(alpha, 3),
            "metallic": round(metal, 3),
            "roughness": round(rough, 3),
        }
    if key not in SPECS:
        continue
    pbr = mat["pbrMetallicRoughness"]
    maps[key] = {}
    for role, channel in [
        ("base", pbr["baseColorTexture"]),
        ("normal", mat["normalTexture"]),
        ("mr", pbr["metallicRoughnessTexture"]),
    ]:
        tex = doc["textures"][channel["index"]]
        image = doc["images"][tex["source"]]
        assert image["name"] == key + "_" + role
        sampler = doc["samplers"][tex["sampler"]]
        assert all(sampler.get(k, 10497) == 10497 for k in ("wrapS", "wrapT"))
        v = doc["bufferViews"][image["bufferView"]]
        offset = 28 + jlen + v.get("byteOffset", 0)
        with Image.open(BytesIO(raw[offset : offset + v["byteLength"]])) as im:
            im.load()
            assert im.size == (2048 if key == COPPER else 1024, 1024)
            rgb = np.asarray(im.convert("RGB"))
            maps[key][role] = {"pixels": im.size, "bytes": v["byteLength"]}
            if role == "mr":
                assert rgb[:, :, 2].max() == 0 and np.ptp(rgb[:, :, 1]) > 5
            if role == "normal":
                assert rgb[:, :, 2].min() > 128 and np.ptp(rgb[:, :, 0]) > 10
            if role == "base":
                maps[key][role]["mean_srgb"] = rgb.mean(axis=(0, 1)).round(1).tolist()
assert maps.keys() == SPECS.keys()
assert len(joinery) == 4
assert joinery["B_ShopGlass"]["opacity"] < joinery["B_ResidentialGlass"]["opacity"]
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
        mat = doc["materials"][part_["material"]]["name"]
        if mat.startswith("B_"):
            assert node["extras"]["rutgers_id"] == "4178" and layer_name.endswith(" B")
        if layer_name == "Facade B":
            assert mat not in ("Window", "Glazing")
            if mat.endswith("Glass"):
                key = name.split(" / ")[1]
                # One two-triangle sheet per opening or continuous glazed run.
                assert len(ids) % 2 == 0
                glass_counts[key] = len(ids) // 2
                local = p.copy()
                local[:, :2] = uv(p[:, :2])
                tri = local[ids]
                n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
                assert np.max(abs(n[:, 2])) < 1e-4 and np.min(np.linalg.norm(n, axis=1)) > 0.33
                glass_geometry[key] = local
            if name == "Facade B / Cinema" and mat == "B_CinemaRed":
                red = uv(p[:, :2])
        if mat in SPECS:
            coords = values(part_["attributes"]["TEXCOORD_0"])
            assert len(coords) == len(p) and np.isfinite(coords).all()
            w, h, nx, ny = SPECS[mat]
            # UV distance along each edge must track the metric mesh after projection
            # onto its dominant site axis. This also catches a stretched wrap or a zero-area UV.
            planar = coords[ids] * [w * nx, h * ny]
            area = np.abs(np.linalg.det(planar[:, 1:] - planar[:, :1]))
            assert area.min() > 1e-9
            tri = p[ids]
            span = np.linalg.norm(tri - np.roll(tri, 1, axis=1), axis=2)
            mapped = np.linalg.norm(planar - np.roll(planar, 1, axis=1), axis=2)
            assert np.allclose(span, mapped, rtol=0.025, atol=0.0001), name
            if mat == COPPER:
                assert p[:, 2].min() >= BASE - 0.001 and p[:, 2].max() <= TOP + 0.001
                if name.startswith("Mass"):
                    assert np.isclose(np.ptp(coords[:, 1]) * ny, 17, atol=0.001)
            elif mat == BRICK:
                assert p[:, 2].min() >= 40.689 and name.startswith("Mass B")
            finishes[mat].append(name)
        # Roof triangles are in the original, untextured material of each mass.
        if layer_name.startswith("Mass") and mat not in SPECS:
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


# K4, G1 and K5 checks on geometry reloaded from the delivered file.
assert glass_counts["Projecting bays"] == 3 * 4
assert glass_counts["Bay returns"] == 3 * 4 * 2
assert glass_counts["Portal"] == 2 * 8 * 2
assert glass_counts["Corner frame"] == 1
assert {
    "Cinema",
    "Cinema return",
    "Upper link",
    "Garden glass",
    "Court access",
} <= glass_counts.keys()
bay = glass_geometry["Projecting bays"]
for center in (-6.7, 6.1, 18.9):
    front = bay[np.abs(bay[:, 0] - center) < 1.5]
    assert len(front) == 16 and np.isclose(np.ptp(front[:, 0]), 2.76, atol=0.001)
    assert np.isclose(np.ptp(front[:, 2]), 11.85, atol=0.001)
returns = glass_geometry["Bay returns"]
assert 0.76 < np.ptp(returns[:, 1]) < 0.91


# Signed distance from the nominal street face. Red must sit behind clear glass.
def depth(points):
    return -points[:, 1] - 4.47 - 0.21 * (points[:, 0] + 13.2) / 63.85


separation = depth(glass_geometry["Cinema"]).min() - depth(red).max()
assert 0.138 < separation < 0.142
stats = {
    "building_b_glazing": {
        "glb": joinery,
        "glass_sheets": glass_counts,
        "cinema_red_setback_m": round(float(separation), 3),
    },
    "building_b_surfaces": {"images": maps, "assignments": finishes},
    "glb_bytes": size,
    "gzip_bytes": len(gzip.compress(raw, mtime=0)),
    "meshes": len(pts),
    "triangles": count,
    "sha256": hashlib.sha256(raw).hexdigest(),
    "units": "metres",
    "origin": [155235, 187849, 35],
    "buildings": {},
}
assert set(finishes[BRICK]) == {"Mass B / Upper wings", "Mass B / Joyce Kilmer"}
assert set(finishes[COPPER]) == {
    "Mass B / Garden",
    "Mass B / Garden lintel 1",
    "Mass B / Joyce Kilmer",
    "Facade B / Corner frame",
}
for name, q in pts.items():
    if name.startswith("Mass B /"):
        x, y = uv(q[:, :2]).T
        assert not ((x > -30.7) & (x < 28.5) & (y < 11) & (q[:, 2] > 55.04)).any(), "Roof sliver"
bands_src = records(DATA / "results/roof_sections.csv")
for k, g in blocks.items():
    plan = sh.union_all(sh.polygons(uv(np.array(top[k]))))
    diff = plan.symmetric_difference(g).area
    assert diff < 0.01 if k != "A" else diff < 450
    heights = sorted(bands[k])
    assert heights == sorted([float(d["roof_navd88_m"]) for d in bands_src if d["block"] == k])
    xy = coordinates("Footprints / " + k)
    assert sh.dwithin(g, sh.points(xy), 0.001).all()
    stats["buildings"][k] = {
        "mapped_area_m2": round(g.area, 3),
        "model_area_m2": round(plan.area, 3),
        "plan_symmetric_difference_m2": round(diff, 4),
        "roof_NAVD88_m": heights,
    }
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
for key in SPECS:
    images = [
        node.image for node in bpy.data.materials[key].node_tree.nodes if node.type == "TEX_IMAGE"
    ]
    assert len(images) == 3 and all(im.packed_file for im in images)
for k in ("B_ResidentialGlass", "B_ShopGlass"):
    nodes = bpy.data.materials[k].node_tree.nodes
    assert {"MIX_SHADER", "BSDF_TRANSPARENT", "FRESNEL"} <= {n.type for n in nodes}
assert scene.camera.name == "Plaza" and scene.unit_settings.system == "METRIC"
assert all(name in scene.objects for name in pts)
assert bpy.data.collections["Footprints"].hide_viewport
stats["blender_cameras"] = len([o for o in scene.objects if o.type == "CAMERA"])
stats["renders"] = sorted([p.name for p in (ROOT / "renders").glob("*.png")])
for n in stats["renders"]:
    with Image.open(ROOT / "renders" / n) as im:
        assert im.size == (1800, 1130)
        im.verify()
assert len(stats["renders"]) == 24 and "Street.png" in stats["renders"]
out = json.dumps(stats, indent=2)
print(out)
(asset / "verification.json").write_text(out + "\n")
