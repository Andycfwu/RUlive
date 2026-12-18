"""Right-handed street metres. Face corner order is counterclockwise from outside."""

from site_a import *
from collections import defaultdict
import struct, json, mapbox_earcut

groups = defaultdict(lambda: defaultdict(list))


def group(n):
    global batch
    batch = groups[n]


def face(m, *pts):
    batch[m].append(pts)


def solid(m, a, b, d):
    a, b, d = map(np.array, (a, b, d))
    q = [a, a + b, a + b + d, a + d]
    return q


def block(m, a, u, v, w):
    a, u, v, w = map(np.array, (a, u, v, w))
    for x, y, z in [(u, v, w), (v, w, u), (w, u, v)]:
        face(m, *solid(m, a, y, x))
        face(m, *solid(m, a + z, x, y))


def cube(m, x, y, z, X, Y, Z):
    assert X > x and Y > y and Z > z
    block(m, (x, y, z), (X - x, 0, 0), (0, Y - y, 0), (0, 0, Z - z))


def disk(m, x, y, r, z, Z, n=20):
    pts = [
        (x + r * math.cos(a), y + r * math.sin(a))
        for a in np.arange(n) * 2 * math.pi / n
    ]
    for p, q in zip(pts, pts[1:] + pts[:1]):
        face(m, (*p, z), (*q, z), (*q, Z), (*p, Z))
        face(m, (*p, Z), (*q, Z), (x, y, Z))
        face(m, (*q, z), (*p, z), (x, y, z))


def cap(poly, h, m, down=False):
    xy = np.array(poly.exterior.coords[:-1])
    for t in mapbox_earcut.triangulate_float64(
        xy, np.array([len(xy)], np.uint32)
    ).reshape(-1, 3):
        face(m, *[(*xy[j], h) for j in (t[::-1] if down else t)])


class Wall:
    def __init__(self, a, b):
        self.p = np.array([*a, 0])
        u = np.array([*b, 0]) - self.p
        self.l = np.linalg.norm(u)
        self.u = u / self.l
        self.v = np.array([self.u[1], -self.u[0], 0])

    def pt(self, x, z, d=0):
        return self.p + self.u * x + self.v * d + [0, 0, z]

    def flat(self, m, x, X, z, Z, d=0):
        if X - x > 1e-5 and Z - z > 1e-5:
            face(
                m,
                self.pt(x, z, d),
                self.pt(X, z, d),
                self.pt(X, Z, d),
                self.pt(x, Z, d),
            )

    def bar(self, m, x, X, z, Z, d, b):
        assert X > x and Z > z and d > b, (x, X, z, Z, d, b)
        block(m, self.pt(x, z, d), self.u * (X - x), -self.v * (d - b), (0, 0, Z - z))

    def jamb(self, m, x, X, z, Z, d, b):
        for i, j, k, l in [(x, z, X, z), (X, z, X, Z), (X, Z, x, Z), (x, Z, x, z)]:
            face(
                m,
                self.pt(i, j, d),
                self.pt(k, l, d),
                self.pt(k, l, b),
                self.pt(i, j, b),
            )


def walls(p):
    pts = list(sh.geometry.polygon.orient(p).exterior.coords)
    return [Wall(a, b) for a, b in zip(pts, pts[1:]) if math.dist(a, b) > 0.001]


colors = dict(
    Brick="fff9ef",
    Sand="dac6a9",
    Stone="ffffff",
    Cap="535352",
    Roof="dbd9cf",
    Metal="c6c5bc",
    Joint="423e39",
    Glass="456476",
    Blue="668594",
    Shade="8d9995",
    Blind="bbc0b6",
    Frit="344958",
    Base="aca69b",
    Ceiling="d1b08b",
    Hands="353637",
    Dial="fff6dc",
    Door="63787c",
    ShopLight="87999a",
    ShopSmoke="45555b",
    TowerPane="bed7e0",
    BridgePane="9fbccc",
    LanternLight="82979e",
    Vents="747470",
    Bronze="624139",
    Silver="e5e6e4",
    Iron="302c30",
    Reveal="323338",
    Leaf="86b82b",
    Cane="8c7965",
    Opal="d0cec0",
    RetailPane="6d99ab",
    DoorPane="7292a2",
    Liner="333e39",
    SmokeBack="495658",
    Ivory="fffcf3",
    Crimson="92232c",
    Scarlet="e13d35",
    RedEdge="621516",
    Copper="de7a30",
    Cream="f4dbc1",
    Wood="ffffff",
)


def write(path):
    doc = dict(
        asset={"version": "2.0", "generator": "RuLive 4177"},
        scene=0,
        scenes=[dict(nodes=[0])],
        nodes=[dict(name="RUL_A", children=[])],
        meshes=[],
        materials=[],
        textures=[],
        images=[],
        bufferViews=[],
        accessors=[],
    )
    buf = bytearray()

    def view(b):
        i = len(doc["bufferViews"])
        doc["bufferViews"].append(
            dict(buffer=0, byteOffset=len(buf), byteLength=len(b))
        )
        buf.extend(b)
        buf.extend(bytes(-len(buf) % 4))
        return i

    def acc(a, t=5126):
        a = np.asarray(a, "<f" if t == 5126 else "<I")
        bv = view(a.tobytes())
        doc["bufferViews"][bv]["target"] = 34962 if t == 5126 else 34963
        k = len(doc["accessors"])
        doc["accessors"].append(
            dict(
                bufferView=bv,
                componentType=t,
                count=len(a),
                type="VEC" + str(a.shape[1]) if a.ndim == 2 else "SCALAR",
                min=a.min(0).reshape(-1).tolist(),
                max=a.max(0).reshape(-1).tolist(),
            )
        )
        return k

    def tex(fn):
        i = len(doc["textures"])
        doc["images"].append(
            dict(
                name="RUL_A_" + fn,
                bufferView=view((Path("src/maps") / fn).read_bytes()),
                mimeType="image/jpeg" if fn.endswith("jpg") else "image/png",
            )
        )
        doc["textures"].append(dict(source=i))
        return dict(index=i)

    blinds = tex("blind.png")
    ids = {}
    nt = 0
    for name, mats in groups.items():
        primitives = []
        key = "RUL_A_" + name
        doc["nodes"][0]["children"].append(len(doc["nodes"]))
        doc["nodes"].append(dict(name=key, mesh=len(doc["meshes"])))
        doc["meshes"].append(dict(name=key, primitives=primitives))
        for m, faces in mats.items():
            if m not in ids:
                ids[m] = len(ids)
                metal = m in ["Metal", "Hands", "Cap", "Silver", "Bronze", "Iron"]
                glass = m in [
                    "Glass",
                    "Blue",
                    "Door",
                    "Frit",
                    "ShopLight",
                    "ShopSmoke",
                    "LanternLight",
                    "RetailPane",
                    "DoorPane",
                    "TowerPane",
                    "BridgePane",
                ]
                col = (np.array(list(bytes.fromhex(colors[m]))) / 255) ** 2.2
                pbr = dict(
                    baseColorFactor=[*col, 1],
                    metallicFactor=0.55 if metal else 0.28 if glass else 0,
                    roughnessFactor=0.32 if metal else 0.18 if glass else 0.79,
                )
                mat = dict(name="RUL_A_" + m, pbrMetallicRoughness=pbr)
                if m in ["Brick", "Stone"]:
                    pre = "" if m == "Brick" else "stone_"
                    pbr.update(
                        baseColorTexture=tex(pre + "base.jpg"),
                        metallicRoughnessTexture=tex(pre + "mr.png"),
                        roughnessFactor=1,
                    )
                    mat["normalTexture"] = tex(pre + "normal.png")
                if m in ["Shade", "Blind"]:
                    pbr.update(baseColorTexture=blinds)
                if m == "Wood":
                    pbr.update(baseColorTexture=tex("wood.jpg"), roughnessFactor=0.43)
                if m in ["RetailPane", "DoorPane", "TowerPane", "BridgePane"]:
                    mat.update(alphaMode="BLEND")
                    pbr["baseColorFactor"][-1] = (
                        0.30 if m == "DoorPane" else 0.39 if m == "RetailPane" else 0.48
                    )
                    pbr.update(
                        metallicFactor=(
                            0.36 if m in ("RetailPane", "DoorPane") else 0.16
                        ),
                        roughnessFactor=0.105,
                    )
                if m == "Silver":
                    pbr["metallicFactor"] = 0.34
                if m == "Dial":
                    mat["emissiveFactor"] = [0.35, 0.29, 0.18]
                doc["materials"].append(mat)
            vs = []
            ns = []
            uv = []
            idx = []
            for n in [3, 4]:
                a = np.array([f for f in faces if len(f) == n])
                if not len(a):
                    continue
                norm = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])
                mag = np.linalg.norm(norm, axis=1)
                assert mag.min() > 1e-8, (name, m, mag.min())
                norm /= mag[:, None]
                idx.extend(
                    (
                        np.arange(len(a))[:, None] * n
                        + len(vs)
                        + np.array([0, 1, 2] if n == 3 else [0, 1, 2, 0, 2, 3])
                    ).flatten()
                )
                vs.extend(a.reshape(-1, 3))
                ns.extend(np.repeat(norm, n, axis=0))

            def gl(a):
                x, y, z = a.T
                return np.stack((c * x + s * y, z, s * x - c * y), 1)

            v = np.array(vs)
            normal = np.array(ns)
            nt += len(idx) // 3
            attr = dict(POSITION=acc(gl(v) + [65, -35, 4]), NORMAL=acc(gl(normal)))
            if m in ["Brick", "Stone"]:
                assert np.max(abs(normal[:, 2])) < 1.0e-8
                tangent = gl(
                    np.column_stack([-normal[:, 1], normal[:, 0], normal[:, 2]])
                )
                attr["TANGENT"] = acc(np.column_stack([tangent, -np.ones(len(v))]))
                u = np.where(
                    abs(normal[:, 0]) > 0.7,
                    np.sign(normal[:, 0]) * v[:, 1],
                    -np.sign(normal[:, 1]) * v[:, 0],
                )
                attr["TEXCOORD_0"] = acc(
                    np.stack((u, -v[:, 2]), 1)
                    / ([3.12, 3.2] if m == "Brick" else [4.8, 2.4])
                )
            if m in ["Blind", "Shade", "Wood"]:
                attr["TEXCOORD_0"] = acc(
                    np.column_stack([v[:, 0] + v[:, 1], -v[:, 2]])
                    / ([0.93, 2.9] if m == "Wood" else [1.0, 1.792])
                )
            primitives.append(
                dict(attributes=attr, material=ids[m], indices=acc(idx, 5125))
            )
    doc["buffers"] = [dict(byteLength=len(buf))]
    j = json.dumps(doc, separators=(",", ":")).encode()
    j += b" " * (-len(j) % 4)
    Path(path).write_bytes(
        struct.pack("<4s4I", b"glTF", 2, 28 + len(j) + len(buf), len(j), 0x4E4F534A)
        + j
        + struct.pack("<I4s", len(buf), b"BIN\0")
        + buf
    )
    print(path, nt, len(ids), Path(path).stat().st_size)
