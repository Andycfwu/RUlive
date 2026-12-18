"""Building-only indexed glTF writer. All construction coordinates are U,V,H."""

from data import *
from collections import defaultdict
from PIL import Image
from io import BytesIO

colors = dict(
    Brick="ffffff",
    Panel="ffffff",
    Lintel="b0a694",
    Grout="776d61",
    Stone="c4bdac",
    Cap="797771",
    Joint="332f2d",
    Frame="373331",
    White="f1f1ee",
    Pull="b8b8b4",
    Shade="e0dece",
    Frit="41494d",
    Glass="537482",
    BlueGlass="46616d",
    Vision="65838a",
    DoorPane="465d61",
    Liner="292e30", Tint="40423d", Flag="737576", FlagWarm="787977", FlagCool="676b6e",
    Roof="5d6264",
    Skirt="635749",
    Lawn="93a375",
    Pavers="b3aba0",
    Paving="c8c4b8",
    Lot="777a7f",
    Shadow="524c4a",
    Iron="4b4844",
    Sign="803641",
)
groups = defaultdict(lambda: defaultdict(list))


def group(n):
    global batch
    batch = groups[n]


def face(m, *vs):
    batch[m].append(vs)


def block(m, a, x, y, z):
    a, x, y, z = map(np.asarray, [a, x, y, z])
    for u, v, w in [(x, y, z), (y, z, x), (z, x, y)]:
        face(m, a, a + v, a + v + u, a + u)
        b = a + w
        face(m, b, b + u, b + u + v, b + v)


def box3(m, x, y, z, X, Y, Z):
    block(m, (x, y, z), (X - x, 0, 0), (0, Y - y, 0), (0, 0, Z - z))


def flat(w, m, x, X, z, Z, d=0):
    if X > x + 1e-6 and Z > z + 1e-6:
        face(m, w.pt(x, z, d), w.pt(X, z, d), w.pt(X, Z, d), w.pt(x, Z, d))


def bar(w, m, x, X, z, Z, d, b):
    assert X > x and Z > z and d > b, (m, x, X, z, Z, d, b)
    block(
        m,
        w.pt(x, z, d),
        np.r_[w.x * (X - x), 0],
        np.r_[w.d * (b - d), 0],
        [0, 0, Z - z],
    )


def reveal(w, m, x, X, z, Z, d, b, t=0, *, open_base=False):
    for a, h, c, k in [(x, z, X, z), (X, z, X, Z), (X, Z, x, Z), (x, Z, x, z)]:

        if open_base and h == k == z:
            continue

        def off(u, v):
            return w.pt(u + (t if u == x else -t), v + (t if v == z else -t), b)

        face(m, w.pt(a, h, d), w.pt(c, k, d), off(c, k), off(a, h))


def top(m, p, z):
    for t in sh.get_parts(sh.constrained_delaunay_triangles(p)):
        tri = sh.orient_polygons(t)
        face(m, *[(*q, z) for q in list(tri.exterior.coords)[:-1]])


def materials():
    rng = np.random.default_rng(4147)
    y, x = np.indices((1024, 1024))
    yy = y % 20
    xx = (x + ((y // 20) % 2) * 26) % 52
    # Nominal 203 x 78 mm modules on a 4 m tile. Offset rows alternate.
    yb = y * 50 // 1024
    yb0 = (y * 50 % 1024) / 50
    xb = x * 20 + 512 * (yb % 2)
    x0 = xb % 1024 / 20
    joint = np.minimum.reduce([yb0, 20.48 - yb0, x0, 51.2 - x0])
    fac = np.clip((joint - 0.45) / 1.22, 0, 1)
    grit = rng.normal(0, 6, (1024, 1024))
    tone = rng.normal(0, 10, (50, 20))[yb, xb // 1024 % 20]
    brick = (
        (np.array([109, 78, 61]) + tone[..., None]) * fac[..., None]
        + np.array([146, 128, 111]) * (1 - fac[..., None])
        + grit[..., None]
    )
    h = fac * 15 + grit * 0.55

    def save(name, a):
        Image.fromarray(np.clip(a, 0, 255).astype("uint8")).save(
            ROOT / "src" / name, quality=91
        )

    save("brick.jpg", brick)
    save(
        "relief.jpg",
        np.stack(
            [
                128 + np.roll(h, 1, 1) - np.roll(h, -1, 1),
                128 + np.roll(h, -1, 0) - np.roll(h, 1, 0),
                254 + grit * 0.15,
            ],
            2,
        ),
    )
    a = np.array(
        Image.fromarray(rng.normal(0, 3, (27, 27)).astype("f")).resize((512, 512))
    )
    save("panel.jpg", np.array([199, 189, 170]) + (a + grit[:512, :512])[..., None])


def write(file, root="RUL_CARR"):
    doc = dict(
        asset={"version": "2.0", "generator": "RuLive Carr Library 4147"},
        scene=0,
        scenes=[dict(nodes=[0])],
        nodes=[dict(name=root, children=[])],
        meshes=[],
        materials=[],
        bufferViews=[],
        accessors=[],
    )
    buf = bytearray()
    mats = {}
    nt = 0

    def view(data, target=None):
        a = dict(buffer=0, byteLength=len(data), byteOffset=len(buf))
        if target:
            a["target"] = target
        doc["bufferViews"].append(a)
        buf.extend(data)
        buf.extend(bytes(-len(buf) % 4))
        return len(doc["bufferViews"]) - 1

    def acc(a, index=False):
        a = np.asarray(a, dtype="<u4" if index else "<f4")
        doc["accessors"].append(
            dict(
                bufferView=view(a.tobytes(), 34963 if index else 34962),
                componentType=5125 if index else 5126,
                count=len(a),
                type="SCALAR" if index else "VEC" + str(a.shape[1]),
                min=a.min(0).reshape(-1).tolist(),
                max=a.max(0).reshape(-1).tolist(),
            )
        )
        return len(doc["accessors"]) - 1

    def tex(name):
        i = len(doc.setdefault("images", []))
        doc["images"].append(
            dict(
                name=root + "_" + name,
                mimeType="image/jpeg",
                bufferView=view((ROOT / "src" / name).read_bytes()),
            )
        )
        doc.setdefault("textures", []).append(dict(source=i))
        return {"index": i}

    for name, mm in groups.items():
        if not mm:
            continue
        key = root + "_" + name
        pr = []
        doc["nodes"][0]["children"].append(len(doc["nodes"]))
        doc["nodes"].append(dict(name=key, mesh=len(doc["meshes"])))
        doc["meshes"].append(dict(name=key, primitives=pr))
        for m, faces in mm.items():
            if m not in mats:
                mats[m] = len(mats)
                glass = m in ["Glass", "BlueGlass", "DoorPane", "Vision", "Frit"]
                metal = m in ["Pull", "White", "Frame", "Iron", "Cap"]
                rgb = (np.array(list(bytes.fromhex(colors[m]))) / 255) ** 2.2
                pbr = dict(
                    baseColorFactor=[*rgb, 0.38 if m == "Vision" else 0.48 if m == "DoorPane" else 1],
                    metallicFactor=0.34 if metal else 0.2 if glass else 0,
                    roughnessFactor=0.33 if metal else 0.15 if glass else 0.79,
                )
                mat = dict(name=root + "_" + m, pbrMetallicRoughness=pbr)
                if m in ("DoorPane","Vision"):
                    mat["alphaMode"] = "BLEND"
                if m in ("Brick", "Panel"):
                    pbr["baseColorTexture"] = tex(m.lower() + ".jpg")
                if m == "Brick":
                    mat["normalTexture"] = tex("relief.jpg")
                doc["materials"].append(mat)
            pos = []
            norm = []
            idx = []
            for n in (3, 4):
                a = np.asarray([q for q in faces if len(q) == n])
                if not len(a):
                    continue
                nn = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])
                mag = np.linalg.norm(nn, axis=1)
                assert mag.min() > 1e-8, (key, m, mag.min())
                idx.extend(
                    (
                        np.arange(len(a))[:, None] * n
                        + len(pos)
                        + ([0, 1, 2] if n == 3 else [0, 1, 2, 0, 2, 3])
                    ).ravel()
                )
                pos.extend(a.reshape(-1, 3))
                norm.extend(np.repeat(nn / mag[:, None], n, axis=0))
            pos = np.array(pos)
            norm = np.array(norm)

            def vec(n):
                e, north = (n[:, :2] @ B).T
                return np.column_stack([e, n[:, 2], -north])

            attrs = dict(POSITION=acc(gl(pos)), NORMAL=acc(vec(norm)))
            nt += len(idx) // 3
            if m in ("Brick", "Panel"):
                tan = np.column_stack([-norm[:, 1], norm[:, 0], np.zeros(len(pos))])
                topmask = np.linalg.norm(tan, axis=1) < 0.1
                tan[topmask] = [1, 0, 0]
                tan /= np.linalg.norm(tan, axis=1)[:, None]
                t = np.cross(norm, tan)
                if m == "Brick":
                    attrs["TANGENT"] = acc(
                        np.column_stack([vec(tan), -np.ones(len(tan))])
                    )
                attrs["TEXCOORD_0"] = acc(
                    np.column_stack([(pos * tan).sum(1), -(pos * t).sum(1)])
                    / (4 if m == "Brick" else 2)
                )
            pr.append(dict(attributes=attrs, indices=acc(idx, True), material=mats[m]))
    doc.update(buffers=[dict(byteLength=len(buf))])
    data = json.dumps(doc, separators=(",", ":")).encode()
    data += b" " * (-len(data) % 4)
    (ROOT / file).write_bytes(
        struct.pack(
            "<4s4I", b"glTF", 2, len(data) + len(buf) + 28, len(data), 0x4E4F534A
        )
        + data
        + struct.pack("<II", len(buf), 0x004E4942)
        + buf
    )
    print(
        file,
        nt,
        "triangles",
        len(mats),
        "materials",
        len(doc["meshes"]),
        "meshes",
        (ROOT / file).stat().st_size,
        "bytes",
    )
