from geo import *
from collections import defaultdict
import json, struct, mapbox_earcut

batches = defaultdict(list)


def tri(group, m, verts, uv=None):
    # xyz already in glTF space
    if uv is None:
        uv = [(0, 0)] * len(verts)
    for i in ([0, 1, 2, 0, 2, 3] if len(verts) == 4 else [0, 1, 2]):
        batches[group, m].append((*verts[i], *uv[i]))


def polygons(g):
    for p in sh.get_parts(g):
        if p.area < 1e-7:
            continue
        rings = [p.exterior, *p.interiors]
        v = np.concatenate([np.array(r.coords)[:-1] for r in rings])
        for idx in mapbox_earcut.triangulate_float64(
            v, np.cumsum([len(r.coords) - 1 for r in rings], dtype="uint32")
        ).reshape(-1, 3):
            yield v[idx]


palette = {
    "Pier":("ffffff",1,0),
    "Enamel":("f3f1e9",.34,.07),
    "Satin":("d8dcd9",.31,.31),
    "Blind":("b0b7b4",.52,.06),
    "Gasket":("282f32",.68,.04),
    "Brick": ("ffffff", 1, 0),
    "Copper": ("ffffff", 1, 0),
    "Roof": ("e2e0d8", 0.8, 0),
    "Cap": ("757980", 0.38, 0.49),
    "Stone": ("c2b7a5", 0.83, 0),
    "Silver": ("c3c7c6", 0.29, 0.57),
    "Reveal": ("52565a", 0.6, 0.15),
    "Glass": ("486375", 0.155, 0.38),
    "Pale": ("779099", 0.19, 0.28),
    "Shade": ("94a0a0", 0.32, 0.15),
    "Spandrel": ("789299", 0.39, 0.36),
    "Wood": ("aa7952", 0.74, 0),
    "Warm": ("af7f68", 0.82, 0),
    "Light": ("ffebc7", 0.4, 0),
}


def write():
    root = {"name": "RUL_C", "children": [], "extras": {"rutgers_id": "4179"}}
    g = dict(
        asset=dict(version="2.0", generator="RuLive 4179"),
        scene=0,
        scenes=[dict(nodes=[0])],
        nodes=[root],
        meshes=[],
        materials=[],
        accessors=[],
        bufferViews=[],
        images=[],
        textures=[],
    )
    blob = bytearray()

    def view(b):
        i = len(g["bufferViews"])
        g["bufferViews"].append(dict(buffer=0, byteOffset=len(blob), byteLength=len(b)))
        blob.extend(b)
        blob.extend(bytes(-len(blob) % 4))
        return i

    def acc(a, t):
        i = len(g["accessors"])
        g["accessors"].append(
            dict(
                bufferView=view(a.tobytes()),
                componentType=5125 if t == "SCALAR" else 5126,
                count=len(a),
                type=t,
                min=a.min(0).tolist(),
                max=a.max(0).tolist(),
            )
        )
        g["bufferViews"][-1]["target"] = 34963 if t == "SCALAR" else 34962
        return i

    for m, (color, r, metal) in palette.items():
        pbr = dict(
            baseColorFactor=[(i / 255) ** 2.2 for i in bytes.fromhex(color)] + [1],
            roughnessFactor=r,
            metallicFactor=metal,
        )
        mat = dict(name="RUL_C_" + m, pbrMetallicRoughness=pbr)
        if m in ("Brick", "Copper", "Pier"):
            key = "B_BuffBrick" if m == "Brick" else ("C_Pier" if m=="Pier" else "B_PatinaCopper")
            pbr["metallicFactor"] = 1
            for role, target, prop in [
                ("base.jpg", pbr, "baseColorTexture"),
                ("mr.png", pbr, "metallicRoughnessTexture"),
                ("normal.png", mat, "normalTexture"),
            ]:
                i = len(g["images"])
                target[prop] = dict(index=i)
                g["textures"].append(dict(source=i))
                g["images"].append(
                    dict(
                        name="RUL_C_" + m + "_" + role.split(".")[0],
                        bufferView=view(
                            (Path("src/textures") / (key + "_" + role)).read_bytes()
                        ),
                        mimeType="image/jpeg" if role.endswith("jpg") else "image/png",
                    )
                )
        g["materials"].append(mat)
    groups = {}
    total = 0
    for (group, m), a in batches.items():
        if group not in groups:
            name = "RUL_C_" + group
            groups[group] = []
            root["children"].append(len(g["nodes"]))
            g["nodes"].append(dict(name=name, mesh=len(g["meshes"])))
            g["meshes"].append(dict(name=name, primitives=groups[group]))
        a = np.array(a, "f").reshape(-1, 3, 5)
        v = a[:, :, :3]
        n = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
        l = np.linalg.norm(n, axis=1)
        ok = l > 1e-8
        d = np.column_stack(
            (a[ok].reshape(-1, 5), np.repeat(n[ok] / l[ok, None], 3, axis=0))
        )
        if m in ("Brick", "Copper", "Pier"):
            delta = a[ok, 1:] - a[ok, 0:1]
            e, f = delta[:, 0], delta[:, 1]
            det = e[:, 3] * f[:, 4] - e[:, 4] * f[:, 3]
            assert (abs(det) > 1e-12).all()
            tan = (e[:, :3] * f[:, 4, None] - f[:, :3] * e[:, 4, None]) / det[:, None]
            tan /= np.linalg.norm(tan, axis=1)[:, None]
            d = np.column_stack(
                (d, np.repeat(np.column_stack((tan, np.sign(det))), 3, axis=0))
            )
        d, idx = np.unique(d, axis=0, return_inverse=True)
        total += idx.size // 3
        at = dict(POSITION=acc(d[:, :3], "VEC3"), NORMAL=acc(d[:, 5:8], "VEC3"))
        if m in ("Brick", "Copper", "Pier"):
            at["TEXCOORD_0"] = acc(d[:, 3:5], "VEC2")
            at["TANGENT"] = acc(d[:, 8:], "VEC4")
        groups[group].append(
            dict(
                attributes=at,
                material=list(palette).index(m),
                indices=acc(idx.astype("uint32").reshape(-1, 1), "SCALAR"),
            )
        )
    g["buffers"] = [dict(byteLength=len(blob))]
    j = json.dumps(g, separators=(",", ":")).encode()
    j += b" " * (-len(j) % 4)
    out = (
        struct.pack("<4sIIII", b"glTF", 2, len(j) + len(blob) + 28, len(j), 0x4E4F534A)
        + j
        + struct.pack("<II", len(blob), 0x004E4942)
        + blob
    )
    Path("model.glb").write_bytes(out)
    print(total, "triangles", len(out), "bytes")
