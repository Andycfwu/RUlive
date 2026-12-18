from site_a import *
from PIL import ImageFont
import sys, struct, json

draft = "--block" in sys.argv
f = open(".work/block.glb" if draft else "model.glb", "rb")
f.seek(12)
doc = json.loads(f.read(struct.unpack("<I", f.read(4))[0] + 4)[4:])
f.read(8)
data = f.read()


def read(idx):
    a = doc["accessors"][idx]
    view = doc["bufferViews"][a["bufferView"]]
    return np.frombuffer(
        data,
        "<f" if a["componentType"] == 5126 else "<I",
        count=a["count"] * (3 if a["type"] == "VEC3" else 1),
        offset=view["byteOffset"],
    )


def street(v):
    x, z, y = v.T
    return np.column_stack(
        [(x - 65) * c + (y - 4) * s, (x - 65) * s - (y - 4) * c, z + 35]
    )


roofs = []
vert = []
alltri = []
for mesh in doc["meshes"]:
    for pr in mesh["primitives"]:
        vv = read(pr["attributes"]["POSITION"]).reshape(-1, 3).astype(float)
        tri = read(pr["indices"]).reshape(-1, 3)
        xyz = street(vv)
        vert.extend(vv)
        alltri.extend(xyz[tri])
        n = np.cross(vv[tri[:, 1]] - vv[tri[:, 0]], vv[tri[:, 2]] - vv[tri[:, 0]])
        assert (
            np.sum(
                n * read(pr["attributes"]["NORMAL"]).reshape(-1, 3)[tri[:, 0]], axis=1
            )
            > 0
        ).all()
        if doc["materials"][pr["material"]]["name"] == "RUL_A_Roof":
            roofs.append(
                (
                    mesh["name"],
                    xyz[:, 2].mean(),
                    sh.union_all([Polygon(t[:, :2]) for t in xyz[tri]]),
                )
            )
v = np.array(vert)
print("Triangles", len(alltri), "bounds", v.min(0), v.max(0))
for i, h in [(0, H), (16, L), (4, H)]:
    en = np.array(foot.exterior.coords[i])
    g = np.array([en[0] - 155235, h - 35, 187849 - en[1]])
    u = v[np.linalg.norm(v - g, axis=1).argmin()]
    print(i, en, g, u, np.linalg.norm((u - g)[[0, 2]]))
    assert np.linalg.norm(u - g) < 0.0001
for name, h, p in roofs:
    print(name, round(h, 6), round(p.area, 2))
out = Image.new("RGB", (1160, 1250), "#152435")
d = ImageDraw.Draw(out)


def txt(x, y, t, size=17, col="white"):
    d.text(
        (x, y),
        t,
        fill=col,
        font=ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", size),
    )


txt(30, 20, "4177    /    Livingston A     •     Roof comparison", 29)
txt(
    30,
    65,
    "Street frame    +V up (NE)    •    white = Rutgers GIS    /    coral = exported roof edges    /    heights in m NAVD88",
)
for i in range(2):
    y, x = np.mgrid[14 : -149 : -1 / 6, -145 : -56 : 1 / 6]
    xy = np.stack([x, y], -1)
    z = sample("building_navd88_m", xy)
    im = sample("plaza_ortho", xy)
    col = np.full_like(im, [35, 51, 66])
    col[z > 0] = [80, 91, 100]
    for h, k in [(L, [255, 180, 75]), (H, [50, 180, 240]), (T, [133, 225, 173])]:
        col[abs(z - h) < 0.35] = k
    X = 30 + i * 565
    out.paste(Image.fromarray(col if i else (im * 0.72).astype("uint8")), (X, 150))
    txt(
        X,
        111,
        ["NJ OGIS   /   2025 orthophoto", "USGS 3DEP   /   2023 building medians"][i],
        20,
    )

    def line(p, k):
        d.line(
            [(X + (x + 145) * 6, 150 + (14 - y) * 6) for x, y in p.exterior.coords],
            fill=k,
            width=2,
        )

    line(A, "white")
    for _, _, p in roofs:
        for q in sh.get_parts(p):
            line(q, "#ff574d")
    d.line([(X + 426, 1100), (X + 486, 1100)], fill="white", width=3)
    txt(X + 426, 1073, "10 m")
txt(30, 1150, "54.172   SW", 19, "#ffb44b")
txt(210, 1150, "60.654   NE and return", 19, "#32b4f0")
txt(470, 1150, "63.844   lantern", 19, "#85e1ad")
txt(700, 1150, "Grey   other returns   /   dark   no sample")
txt(
    30,
    1193,
    "RuLive derivative   •   ±0.35 m bands   •   apron includes open space   •   tower front and link limits interpreted",
)
out.save("previews/" + ("Before-" if draft else "") + "Overlay.png")
if not draft:
    assert doc["nodes"][0]["name"] == "RUL_A" and doc["scenes"] == [{"nodes": [0]}]
    assert all(
        k["name"].startswith("RUL_A_") for k in doc["nodes"][1:] + doc["materials"]
    )
    assert not any(k in doc for k in ["cameras", "lights"]) and len(doc["images"]) == 8
    assert all("bufferView" in t for t in doc["images"])
    from io import BytesIO

    assert not any(
        set(node) & {"matrix", "translation", "rotation", "scale"}
        for node in doc["nodes"]
    )
    assert not any("uri" in item for item in doc["buffers"] + doc["images"])
    for image in doc["images"]:
        view = doc["bufferViews"][image["bufferView"]]
        a = view.get("byteOffset", 0)
        raw = data[a : a + view["byteLength"]]
        assert raw == (Path("src/maps") / image["name"][6:]).read_bytes()
        im = Image.open(BytesIO(raw))
        print(image["name"], *im.size)
        assert max(im.size) <= 2048
        im.verify()
    print(
        "Identity transforms / embedded maps / mesh count",
        len(doc["meshes"]),
        "primitives",
        sum(len(x["primitives"]) for x in doc["meshes"]),
    )
    assert len(alltri) < 100000 and Path("model.glb").stat().st_size < 10 * 1024**2
    expected = {
        "Southwest": L,
        "Return": H,
        "SouthBridge": L,
        "NorthBridge": H,
        "Lantern": T,
        "Shoulder0": L,
        "Shoulder1": L,
        "EndBay": L,
        "Clock": 57.45,
    }
    for name, h, p in roofs:
        assert abs(h - expected.pop(name[6:])) < 0.00001
    assert not expected
    # Project exported triangles onto tested rays in street coordinates.
    triangles = np.array(alltri)

    def hits(start, vec):
        a, b, d = triangles.transpose(1, 0, 2)
        e = b - a
        f = d - a
        k = np.cross(vec, f)
        dot = lambda a, b: np.einsum("ij,ij->i", a, b)
        denom = dot(e, k)
        mask = np.abs(denom) > 1e-9
        e, f, k, denom, a = [v[mask] for v in [e, f, k, denom, a]]
        q = start - a
        r = np.cross(q, e)
        u = dot(q, k) / denom
        v = (r @ vec) / denom
        t = dot(f, r) / denom
        return t[(u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0)]

    for y in [-93, -92, -91.4, -72.95, -72.45, -71.98]:
        for z in [35.85, 36.9, 38.1]:
            assert not (hits([-106, y, z], [-1, 0, 0]) < 27).any(), (y, z)
        head = 35.67 + min(hits([-122, y, 35.67], [0, 0, 1]))
        print("Passage V", y, "soffit", round(head, 3))
        assert abs(head - 39.85) < 0.001
    count = 0
    for mesh in doc["meshes"]:
        for pr in mesh["primitives"]:
            if doc["materials"][pr["material"]]["name"] != "RUL_A_Door":
                continue
            vv = street(read(pr["attributes"]["POSITION"]).reshape(-1, 3).astype(float))
            for quad in vv.reshape(-1, 4, 3):
                u = quad[1] - quad[0]
                u /= np.linalg.norm(u)
                direction = np.array([u[1], -u[0], 0])
                for off in [-0.55, 0, 0.55]:
                    distance = hits(
                        quad.mean(0) + off * u + 0.38 * direction, direction
                    )
                    assert not (distance < 1.55).any(), (mesh["name"], quad)
                count += 1
    print("Clock lobby approaches sampled", count)
    assert count == 1
