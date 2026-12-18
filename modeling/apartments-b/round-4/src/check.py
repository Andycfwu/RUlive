"""Independent GLB checks and north-up plan. All distances in metres."""

import hashlib
import io
import json
import struct
import sys
from collections import Counter

import numpy as np
import shapely as sh
from PIL import Image, ImageDraw, ImageFont

from site_b import (
    BASE,
    OFFSET,
    OUT,
    P3,
    WORK,
    en,
    footprint,
    grade,
    heights,
    locators,
    street,
)

before = "--baseline" in sys.argv
path = WORK / "before.glb" if before else BASE / "model.glb"
raw = path.read_bytes()
magic, v, total, n, typ = struct.unpack_from("<4s4I", raw)
assert (magic, v, total, typ) == (b"glTF", 2, len(raw), 0x4E4F534A)
d = json.loads(raw[20 : 20 + n])
data = memoryview(raw)[28 + n :]
assert len(d["buffers"]) == 1 and "uri" not in d["buffers"][0]


def buf(index):
    b = d["bufferViews"][index]
    off = b.get("byteOffset", 0)
    return data[off : off + b["byteLength"]]


def decode(index):
    item = d["accessors"][index]
    s = {"VEC3": 3, "VEC2": 2, "SCALAR": 1}[item["type"]]
    return np.frombuffer(
        buf(item["bufferView"]),
        dtype={5123: "<u2", 5125: "<u4", 5126: "<f4", 5121: "u1"}[item["componentType"]],
        count=item["count"] * s,
        offset=item.get("byteOffset", 0),
    ).reshape(-1, s)


nodes = d["nodes"]
(root,) = d["scenes"][d.get("scene", 0)]["nodes"]
assert nodes[root]["name"] == "RUL_B" and set(nodes[root]["children"]) == set(range(len(nodes))) - {
    root
}
assert "cameras" not in d and "animations" not in d
assert not set(nodes[root]) & {"matrix", "translation", "rotation", "scale"}
mats = [m["name"] for m in d["materials"]]
textures = {}
for im in d["images"]:
    assert "uri" not in im
    with Image.open(io.BytesIO(buf(im["bufferView"]))) as image:
        assert max(image.size) <= 2048
        textures[im["name"]] = list(image.size)
        image.verify()
roofs = {h: [] for h in heights}
by_mat = Counter()
triangles = {}
courses = {}
degenerate = 0
for i in nodes[root]["children"]:
    node = nodes[i]
    name = node["name"]
    assert name.startswith("RUL_B_") and node["extras"]["rutgers_id"] == "4178"
    assert "matrix" not in node
    from scipy.spatial.transform import Rotation

    rot = Rotation.from_quat(node.get("rotation", [0, 0, 0, 1]))
    scale = np.array(node.get("scale", [1, 1, 1]))
    assert np.all(scale > 0)
    for p in d["meshes"][node["mesh"]]["primitives"]:
        a = p["attributes"]
        mat = mats[p["material"]]
        ix = decode(p["indices"]).reshape(-1, 3)
        by_mat[mat] += len(ix)
        q = rot.apply(decode(a["POSITION"]) * scale) + node.get("translation", [0, 0, 0])
        assert np.isfinite(q).all() and ix.max() < len(q)
        normals = decode(a["NORMAL"])
        assert np.allclose(np.linalg.norm(normals, axis=1), 1.0, atol=0.001)
        if "TEXCOORD_0" in a:
            assert np.isfinite(decode(a["TEXCOORD_0"])).all()
        pts = np.stack([q[:, 0], -q[:, 2], q[:, 1]], axis=1)
        tri = pts[ix]
        lengths = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
        degenerate += int(np.sum(lengths < 1.0e-10))
        if node["extras"]["layer"] == "Mass B":
            for h in heights:
                roofs[h].extend(
                    tri[np.all(abs(tri[:, :, 2] + 35 - h) < 0.0002, axis=1), :, :2] + OFFSET
                )
        if mat == "B_PatinaCopper":
            assert abs(np.ptp(q[:, 1]) - 7.976) < 0.001
            # Only vertical triangles count. The projecting head also has plan UVs.
            front = decode(a["TEXCOORD_0"])[ix][np.ptp(q[ix, 1], axis=1) > 0.001]
            courses[name] = float(np.ptp(front[:, :, 1]) * 15)
            assert abs(courses[name] - 17.0) < 0.001, (name, courses[name])
        triangles[name, mat] = street(tri)
polys = [sh.union_all(sh.polygons(np.array(roofs[z]))) for z in heights]
plan = sh.union_all(polys)
err = plan.symmetric_difference(footprint).area
assert err < 0.01 and len(courses) == 4
controls = np.array(footprint.exterior.coords)
verts = sh.get_coordinates(plan)
anchors = []
for k in (0, 1):
    anchor = controls[np.argmin(controls[:, 0]) if k == 0 else np.argmax(controls[:, 0])]
    nearest = verts[np.linalg.norm(verts - anchor, axis=1).argmin()]
    delta = float(np.linalg.norm(anchor - nearest))
    assert delta < 0.10
    anchors.append({"gis": anchor.tolist(), "export": nearest.tolist(), "offset_m": delta})


def overlay():
    im = Image.new("RGB", (1500, 1200), "#f9f8f4")
    dr = ImageDraw.Draw(im)
    face = "/System/Library/Fonts/Supplemental/Arial"

    def label(point, txt, size=23, color="#26343f", bold=False):
        font = ImageFont.truetype(face + (" Bold" if bold else "") + ".ttf", size)
        dr.text(point, txt, font=font, fill=color)

    def xy(p):
        return tuple(
            (np.array([104.0, 158.0]) + (np.array(p) - [155255.0, 187916.0]) * [8.75, -8.75])
            .round()
            .astype(int)
        )

    label((65, 46), "Livingston B    /    4178", 46, bold=True)
    label(
        (66, 104),
        "Roof projection from GLB    •    Rutgers GIS overlay    •    EPSG 6526    •    metres",
        24,
    )
    palette = ["#80afae", "#d9c8af", "#ac9688"]
    for poly, col in zip(polys, palette):
        for part in sh.get_parts(poly):
            dr.polygon([xy(p) for p in part.exterior.coords], fill=col, outline="#0f3a48", width=4)
    dr.line([xy(p) for p in footprint.exterior.coords], fill="#d23246", width=2)
    for i, item in enumerate(anchors):
        x, y = xy(item["gis"])
        dr.ellipse((x - 8, y - 8, x + 8, y + 8), fill="#26343f")
        label((x - 26, y - 38), str(i + 1), 26, bold=True)
    for u, v, letter in [(-8.65, -4.7, "C"), (-19, 2, "R"), (44.6, 33.4, "P")]:
        x, y = xy(en(u, v))
        dr.ellipse((x - 19, y - 19, x + 19, y + 19), fill="#233945")
        label((x - 9, y - 14), letter, 22, "white", True)
    dr.line([xy(en(-51, -9.5)), xy(en(50, -9.5))], width=3, fill="#70818b")
    label((88, 822), "Joyce Kilmer Avenue", 22)
    x = 1176
    label((x, 208), "NAVD88  /  m", 26, bold=True)
    for i, h in enumerate(heights):
        y = 260 + 48 * i
        dr.rectangle((x, y, x + 32, y + 27), fill=palette[i])
        label((x + 55, y), f"{h:.3f}", 24)
    label((x, 456), "Rutgers footprint", 23, "#d23246", True)
    label((x, 491), "Roof outline", 23, "#0f3a48")
    for i, txt in enumerate(["C   Cinema doors", "R   Recess", "P   Covered walk"]):
        label((x, 594 + 44 * i), txt, 23)
    label((x, 808), "N", 24, bold=True)
    dr.polygon([(x + 8, 846), (x - 3, 894), (x + 8, 881), (x + 19, 894)], fill="#26343f")
    dr.line([(x, 1001), (x + 175, 1001)], fill="#26343f", width=5)
    label((x, 1014), "20 m")
    label(
        (65, 1135),
        f"Plan difference    {err:.4f} m²      /      Largest anchor offset    {max(a['offset_m'] for a in anchors):.6f} m      /      Numerical placement check",
        23,
    )
    im.save(WORK / "before-plan.png" if before else OUT / "Plan.png")


overlay()
report = {
    "sha256": hashlib.sha256(raw).hexdigest(),
    "bytes": len(raw),
    "triangles": sum(by_mat.values()),
    "degenerate": degenerate,
    "material_count": len(mats),
    "objects": len(nodes) - 1,
    "materials": by_mat,
    "textures": textures,
    "roof_areas_m2": {k: p.area for k, p in zip(heights, polys)},
    "plan_area": plan.area,
    "source_area": footprint.area,
    "difference_m2": err,
    "anchors": anchors,
    "approaches": locators(),
    "cinema_threshold_en": en(-8.65, -4.7).tolist(),
    "cinema_grade": grade(-8.65, -4.7),
}
report["copper_courses"] = courses
# Compare bytes against the shared GLB independently of the private isolated baseline.
shared = (P3 / "assets/Livingston-Plaza.glb").read_bytes()
size = struct.unpack_from("<I", shared, 12)[0]
original = json.loads(shared[20 : 20 + size])
assert d["samplers"] == original["samplers"]
assert all(t["sampler"] == 0 and 0 <= t["source"] < len(d["images"]) for t in d["textures"])
preserved = {}
for im in original["images"]:
    if not im["name"].startswith(("B_BuffBrick_", "B_PatinaCopper_")):
        continue
    b = original["bufferViews"][im["bufferView"]]
    start = 28 + size + b.get("byteOffset", 0)
    (same,) = [m for m in d["images"] if m["name"] == im["name"]]
    payload = buf(same["bufferView"])
    assert shared[start : start + b["byteLength"]] == payload
    preserved[im["name"]] = hashlib.sha256(payload).hexdigest()
assert len(preserved) == 6
report["identical_to_phase_3a"] = preserved
if not before:
    assert not degenerate and len(raw) < 10 * 1024**2 and sum(by_mat.values()) < 100000
    assert "KHR_lights_punctual" not in d.get("extensionsUsed", [])
    from checks_front import check_front
    from frames import verify

    report["portable"] = verify()

    report["front"] = check_front(triangles, d)
(WORK / "before.json" if before else BASE / "verification.json").write_text(
    json.dumps(report, indent=2) + "\n"
)
print(report)
