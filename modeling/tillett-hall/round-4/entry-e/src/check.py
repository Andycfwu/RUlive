from site4146 import *
import struct, hashlib
from scipy.spatial import cKDTree


def load(file):
    b = Path(file).read_bytes()
    l = struct.unpack_from("<I", b, 12)[0]
    data = json.loads(b[20 : 20 + l])
    start = 28 + l

    def acc(k):
        a = data["accessors"][k]
        assert a["componentType"] == 5126
        offset = data["bufferViews"][a["bufferView"]]["byteOffset"]
        return (
            np.frombuffer(b, "<f4", count=a["count"] * 3, offset=start + offset)
            .reshape(-1, 3)
            .astype(float)
        )

    meshes = {}
    for mesh in data["meshes"]:
        tri = []
        for prim in mesh["primitives"]:
            att = prim["attributes"]
            assert "indices" not in prim
            a = acc(att["POSITION"]).reshape(-1, 3, 3)
            n = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0])
            n /= np.linalg.norm(n, axis=1)[:, None]
            assert ((acc(att["NORMAL"]) * n.repeat(3, axis=0)).sum(1) > 0.999).all()
            tri.append(a)
        meshes[mesh["name"]] = np.concatenate(tri)
    return data, meshes


def real(a):
    f = a.reshape(-1, 3)
    return np.c_[f[:, 0] + 155235, 187849 - f[:, 2], 35 + f[:, 1]].reshape(a.shape)


def hit(t, q):
    a = t[((t[:, :, :2].min(1) <= q).all(1)) & ((t[:, :, :2].max(1) >= q).all(1))]
    vals = []
    for i, j, k in a:
        d = np.column_stack([j - i, k - i])
        if abs(np.linalg.det(d[:2])) < 1e-9:
            continue
        w = np.linalg.solve(d[:2], q - i[:2])
        if min(w) > -1e-7 and sum(w) < 1.0000001:
            vals.append(i[2] + d[2] @ w)
    return max(vals, default=None)


data, m = load("model.glb")
assert data["scenes"] == [dict(nodes=[0])] and data["nodes"][0]["name"] == "RUL_TILLETT"
assert set(data["nodes"][0]["children"]) == set(range(1, len(data["nodes"])))
assert all(
    not (set(n) & {"rotation", "matrix", "translation", "scale"}) for n in data["nodes"]
)
assert all(
    i["name"].startswith("RUL_TILLETT_")
    for i in data["nodes"][1:] + data["materials"] + data["meshes"]
)
assert all("bufferView" in i for i in data["images"])
total = np.concatenate(list(m.values()))
allEN = real(total)
r = np.concatenate([m["RUL_TILLETT_" + s] for s in ["R01", "R02"]]).reshape(-1, 3)
anchors = {}
for i, pt in enumerate(V[:-1]):
    err = np.linalg.norm(real(r)[:, :2] - pt, axis=1)
    assert err.min() < 0.0001
    anchors[i] = dict(
        source=pt.tolist(),
        glTF=r[err.argmin()].tolist(),
        exported=real(r)[err.argmin()].tolist(),
        error=err.min(),
    )
roofs = {}
for z in levels[1:8]:
    name = z["id"]
    q = np.array([float(z[k]) for k in ("example_E", "example_N")])
    a = hit(real(m["RUL_TILLETT_" + name]), q)
    assert abs(a - float(z["H_NAVD88"])) < 0.00001
    roofs[name] = [q.tolist(), a, hit(allEN, q)]
tri = real(r.reshape(-1, 3, 3))
area = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])[:, 2] / 2
assert area.min() > 0 and abs(area.sum() - P.area) < 0.005
terrain = real(np.concatenate(list(load("../../round-2/studies/ground.glb")[1].values())))
tree = cKDTree(en(g[:, :2]))


def check(q):
    d, i = tree.query(q)
    return [hit(terrain, q), round(d, 4), g[i, 2]]


approach = rows(Path("../../../round-6/4146-ground.csv"))
with open("preview-only.csv", "w") as f:
    w = csv.writer(f)
    w.writerow(
        [
            "edge",
            "along_m",
            "offset",
            "sample_E",
            "sample_N",
            "master_H",
            "preview_H",
            "nearest_cell_m",
            "nearest_H",
        ]
    )
    for a in approach:
        w.writerow(
            [
                a[k]
                for k in (
                    "v1",
                    "along_m",
                    "offset_m",
                    "sample_E",
                    "sample_N",
                    "master_H",
                )
            ]
            + check(np.array([float(a[k]) for k in ("sample_E", "sample_N")]))
        )
posts = real(m["RUL_TILLETT_TrialPosts"]).reshape(-1, 3)
supports = []
for a in rows("controls.csv"):
    if a["frame"] != "site":
        continue
    q = np.array([float(a[k]) for k in ["E", "N"]])
    if a["feature"] == "post foot":
        z = posts[
            (abs(posts[:, 2] - 36.21) < 0.0001)
            & (np.linalg.norm(posts[:, :2] - q, axis=1) < 0.6)
        ]
        assert (
            len(z) > 0
            and np.linalg.norm((z[:, :2].max(0) + z[:, :2].min(0)) / 2 - q) < 0.00005
        )
        assert abs(hit(real(m["RUL_TILLETT_Underside"]), q) - 39.91) < 0.00005
    supports.append(
        [
            a["group"],
            a["feature"],
            *q,
            float(a["test_H"]) if a["test_H"] else None,
            *check(q),
        ]
    )
f = Path("model.glb")
info = dict(
    sha256=hashlib.sha256(f.read_bytes()).hexdigest(),
    bytes=f.stat().st_size,
    triangles=len(total),
    materials=len(data["materials"]),
    images=len(data["images"]),
    boundsENH=[allEN.min((0, 1)).tolist(), allEN.max((0, 1)).tolist()],
    dimensionsENH=np.ptp(allEN, axis=(0, 1)).tolist(),
    roofArea=area.sum(),
    anchors=anchors,
    roofSampleEN_meshH_topH=roofs,
    supports_group_role_E_N_trialH_previewH_nearestDist_nearestH=supports,
)
Path("checks.json").write_text(json.dumps(info, indent=2))
print(
    info["sha256"],
    info["dimensionsENH"],
    info["roofArea"],
    anchors[12],
    anchors[23],
    roofs,
)
