from read import read
from geo import *
import json, hashlib

g, get, b = read("model.glb")
assert g["scenes"] == [dict(nodes=[0])] and g["nodes"][0]["name"] == "RUL_C"
assert all(
    n["name"].startswith("RUL_C_")
    for n in g["nodes"][1:] + g["materials"] + g["meshes"]
)
assert not any(
    k in n for n in g["nodes"] for k in ("matrix", "translation", "scale", "rotation")
)
assert all("bufferView" in i for i in g["images"])
T = []
decks = []
anchors = []
roofs = []


def local(v):
    return np.column_stack(((v[:, [0, 2]] * [1, -1] - [65, -4]) @ R, v[:, 1] + 35))


for m in g["meshes"]:
    for p in m["primitives"]:
        a = p["attributes"]
        v = get(a["POSITION"]).astype(float)
        idx = get(p["indices"]).reshape(-1, 3)
        t = v[idx]
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        n /= np.linalg.norm(n, axis=1)[:, None]
        assert (np.sum(n[:, None] * get(a["NORMAL"])[idx], axis=2) > 0.999).all()
        T.append(local(v)[idx])
        if m["name"] == "RUL_C_Deck":
            assert (n[:, 1] > 0.999).all()
            decks.append(t)
D = np.concatenate(decks)
T = np.concatenate(T)
for p, h in zip(parts, levels):
    d = D[abs(D[:, 0, 1] + 35 - h) < 0.001]
    area = np.cross(d[:, 1] - d[:, 0], d[:, 2] - d[:, 0])[:, 1].sum() / 2
    assert abs(area - p.area) < 0.005
    roofs.append(
        dict(target=h, actual=float(d[0, 0, 1] + 35), area=area, gisCut=p.area)
    )
v = D.reshape(-1, 3)
for i in [4, 19, 24, 14]:
    x, y = P.exterior.coords[i]
    X, Z, Y = xyz(x, y, 35)
    dist = np.hypot(v[:, 0] - X, v[:, 2] - Y)
    a, h, b = v[dist.argmin()]
    assert dist.min() < 0.0001
    anchors.append(
        dict(
            sourceEN=[155235 + X, 187849 - Y],
            glTF=[a, h, b],
            exportEN=[155235 + a, 187849 - b],
            error_m=dist.min(),
        )
    )
# Check central corridor volumes by clipping projected triangles within a height interval.
for x, y, u, v, z in [(85, 30, 99, 36.8, 40.44), (152, -6, 159.5, 10, 41.44)]:
    inside = (T[:, :, 2].min(1) < z) & (T[:, :, 2].max(1) > 36)
    assert not sh.intersects(sh.polygons(T[inside, :, :2]), box(x, y, u, v)).any()
# Read grade from the actual Phase 3A triangles (including retained passage floor).
base, access, _ = read("../../phase-3a/assets/Livingston-Plaza.glb")
ground = []
for n in base["nodes"]:
    if not n["name"].startswith(("Paths /", "Terrain /", "Facade C / Passage floor")):
        continue
    for p in base["meshes"][n["mesh"]]["primitives"]:
        ground.append(
            local(access(p["attributes"]["POSITION"]) + n["translation"])[
                access(p["indices"]).reshape(-1, 3)
            ]
        )
A = np.concatenate(ground)


def height(x, y):
    t = A[((A[:, :, :2].min(1) <= [x, y]) & (A[:, :, :2].max(1) >= [x, y])).all(1)]
    hits = []
    for a, b, c in t:
        mat = np.stack([b - a, c - a], axis=1)
        if abs(np.linalg.det(mat[:2])) < 1e-10:
            continue
        u, v = np.linalg.solve(mat[:2], [x, y] - a[:2])
        if min(u, v, 1 - u - v) >= -1e-5:
            hits.append(float((a + mat @ [u, v])[2]))
    return max(hits) if hits else None


stations = []
for x, y, z in [
    (86, 41.8, 36.51),
    (86.15, 15.73, 36.59),
    (98.3, 15.55, 36.477),
    (162.77, 10.55, 37.117),
    (151.8, 2.1, 37.37),
    (159.8, 2.1, 37.415),
    (86.4, 33, 40.46),
    (92, 33, 40.46),
    (97.8, 33, 40.46),
    (155, -5.55, 41.47),
    (155, 2, 41.47),
    (155, 9.5, 41.47),
]:
    h = height(x, y)
    stations.append(
        dict(uv=[x, y], grade=h, reference=z, difference=z - h if h else None)
    )
result = dict(
    bytes=Path("model.glb").stat().st_size,
    sha256=hashlib.sha256(Path("model.glb").read_bytes()).hexdigest(),
    triangles=len(T),
    materials=len(g["materials"]),
    anchors=anchors,
    roofs=roofs,
    stations=stations,
)
Path("checks.json").write_text(json.dumps(result, indent=2))
print(result)
