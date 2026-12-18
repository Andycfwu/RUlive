from site4146 import *
from collections import defaultdict
from PIL import Image
import struct, io

colors = dict(
    Precast="cec6b4",
    Panel="bbb4a6",
    Rim="ded6c6",
    Seal="393d40",
    Reveal="79766b",
    Soffit="a59e8d",
    Frame="6d675f",
    Glass="354955",
    Glazing="578196",
    Shade="64747a",
    Blind="999d95",
    Brick="905f4b",
    Roof="696e70",
    Membrane="d2d1c9",
    Coping="98928a",
    Louver="595e5e",
    Plant="989c96",
    Unresolved="a8a397",
    Recess="78746b",
    Tin="bec4b3",
    Study="ab6743",
    Landing="bcb4a3",
    Rail="d8d2c2",
)
prefix = "RUL_TILLETT"


class Mesh:
    def __init__(self):
        self.data = defaultdict(lambda: defaultdict(list))

    def poly(self, name, m, pts):
        for j in range(1, len(pts) - 1):
            self.data[name][m].append([pts[0], pts[j], pts[j + 1]])

    def flat(self, name, m, geom, h, up=True):
        for t in sh.get_parts(sh.constrained_delaunay_triangles(geom)):
            a = np.array(t.exterior.coords[:3])
            if t.exterior.is_ccw != up:
                a = a[::-1]
            self.poly(name, m, [[*x, h] for x in a])

    def sides(self, name, m, geom, a, b):
        for part in sh.get_parts(sh.orient_polygons(geom, exterior_cw=True)):
            if part.geom_type != "Polygon":
                continue
            for ring in [part.exterior, *part.interiors]:
                for x, y in zip(ring.coords, ring.coords[1:]):
                    self.poly(name, m, [[*x, a], [*x, b], [*y, b], [*y, a]])

    def solid(self, name, m, geom, a, b, top=None):
        self.sides(name, m, geom, a, b)
        self.flat(name, m, geom, a, False)
        self.flat(name, top or m, geom, b)

    def write(self, file, root=prefix):
        g = dict(
            asset=dict(version="2.0", generator="RUlive 4146"),
            scene=0,
            scenes=[dict(nodes=[0])],
            nodes=[dict(name=root, children=[])],
            meshes=[],
            materials=[],
            buffers=[],
            bufferViews=[],
            accessors=[],
        )
        raw = bytearray()
        mats = {}

        def view(b):
            k = len(g["bufferViews"])
            g["bufferViews"].append(
                dict(buffer=0, byteOffset=len(raw), byteLength=len(b))
            )
            raw.extend(b)
            raw.extend(bytes(-len(raw) % 4))
            return k

        def acc(a):
            a = np.array(a, "<f4")
            k = len(g["accessors"])
            g["accessors"].append(
                dict(
                    bufferView=view(a.tobytes()),
                    componentType=5126,
                    count=len(a),
                    type="VEC" + str(a.shape[1]),
                    min=a.min(0).tolist(),
                    max=a.max(0).tolist(),
                )
            )
            g["bufferViews"][-1]["target"] = 34962
            return k

        for name, mp in self.data.items():
            key = root + "_" + name
            pr = []
            for m, faces in mp.items():
                grain = m in ("Precast", "Brick", "Panel", "Unresolved", "OchreBrick")
                if m not in mats:
                    mats[m] = len(mats)
                    rgb = np.array(list(bytes.fromhex(colors[m]))) / 255
                    pbr = dict(
                        baseColorFactor=[*((rgb + 0.055) / 1.055) ** 2.4, 1],
                        roughnessFactor=0.24 if m in ("Glass", "Shade") else 0.84,
                        metallicFactor=(
                            0.36 if m in ("Glass", "Frame", "Coping", "Shade") else 0
                        ),
                    )
                    if grain:
                        rng = np.random.default_rng(4146)
                        y, x = np.indices((512, 512))
                        base = rgb * 255 + rng.normal(0, 6, (512, 512, 1))
                        if m in ("Brick","OchreBrick"):
                            xx = (x + 24 * (y // 16 % 2)) % 64
                            base += (
                                rng.normal(0, 10, (32, 9))[
                                    y // 16, ((x + 24 * (y // 16 % 2)) % 512) // 64
                                ]
                            )[:, :, None]
                            base[(xx < 2) | (y % 16 < 2)] = [159, 143, 128] if m=="Brick" else [139,118,99]
                        b = io.BytesIO()
                        Image.fromarray(np.clip(base, 0, 255).astype("uint8")).save(
                            b, "JPEG", quality=92
                        )
                        i = len(g.setdefault("images", []))
                        g["images"].append(
                            dict(bufferView=view(b.getvalue()), mimeType="image/jpeg")
                        )
                        g.setdefault("textures", []).append(dict(source=i))
                        pbr.update(
                            baseColorFactor=[1, 1, 1, 1], baseColorTexture=dict(index=i)
                        )
                    g["materials"].append(
                        dict(name=root + "_" + m, pbrMetallicRoughness=pbr)
                    )
                    if m == "Glazing":
                        pbr.update(roughnessFactor=0.18, metallicFactor=0.32)
                        pbr["baseColorFactor"][3] = 0.29
                        g["materials"][-1]["alphaMode"] = "BLEND"
                f = np.array(faces).reshape(-1, 3)
                q = en(f[:, :2])
                a = (
                    np.c_[q[:, 0] - 155235, f[:, 2] - 35, 187849 - q[:, 1]]
                    .astype("f")
                    .reshape(-1, 3, 3)
                )
                n = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])
                L = np.linalg.norm(n, axis=1)
                ok = L > 1e-7
                a = a[ok]
                n = n[ok] / L[ok, None]
                if len(a) == 0:
                    continue
                at = dict(
                    POSITION=acc(a.reshape(-1, 3)), NORMAL=acc(n.repeat(3, axis=0))
                )
                if grain:
                    f = f.reshape(-1, 3, 3)[ok].reshape(-1, 3)
                    at["TEXCOORD_0"] = acc(
                        np.c_[
                            f[:, 0] + f[:, 1],
                            -f[:, 2] + 0.07 * f[:, 0] * (abs(n[:, 1]).repeat(3) > 0.9),
                        ]
                        / [2.2, 2.45]
                    )
                pr.append(dict(attributes=at, material=mats[m]))
            g["nodes"][0]["children"].append(len(g["nodes"]))
            g["nodes"].append(dict(name=key, mesh=len(g["meshes"])))
            g["meshes"].append(dict(name=key, primitives=pr))
        g["buffers"] = [dict(byteLength=len(raw))]
        b = json.dumps(g, separators=(",", ":")).encode()
        b += b" " * (-len(b) % 4)
        Path(file).write_bytes(
            struct.pack("<4sIII4s", b"glTF", 2, 28 + len(b) + len(raw), len(b), b"JSON")
            + b
            + struct.pack("<I4s", len(raw), b"BIN\0")
            + raw
        )


class Face:
    # CW plan traversal. Positive depth points outdoors.
    def __init__(self, mesh, name, a, b):
        self.obj = mesh
        self.name = name
        self.a = np.array(a)
        t = np.subtract(b, a)
        self.L = np.linalg.norm(t)
        self.t = t / self.L
        self.n = np.array([-self.t[1], self.t[0]])

    def pt(self, x, d):
        return self.a + self.t * x + self.n * d

    def pane(self, m, l, r, b, h, d):
        a, z = self.pt(l, d), self.pt(r, d)
        self.obj.poly(self.name, m, [[*a, b], [*a, h], [*z, h], [*z, b]])

    def bar(self, m, l, r, b, h, d, e):
        self.obj.solid(
            self.name,
            m,
            sh.Polygon([self.pt(l, d), self.pt(l, e), self.pt(r, e), self.pt(r, d)]),
            b,
            h,
        )
