"""Read-only surface intersections, in Phase 3A street coordinates."""

from read import read
from geo import *
from functools import lru_cache


def local(v):
    return np.column_stack(((v[:, [0, 2]] * [1, -1] - [65, -4]) @ R, v[:, 1] + 35))


def triangles(path):
    g, get, _ = read(path)
    for n in g["nodes"]:
        if "mesh" not in n:
            continue
        for p in g["meshes"][n["mesh"]]["primitives"]:
            v = local(
                get(p["attributes"]["POSITION"]).astype(float)
                + n.get("translation", [0, 0, 0])
            )
            yield n["name"], g["materials"][p["material"]]["name"], v[
                (get(p["indices"]) if "indices" in p else np.arange(len(v))).reshape(-1,3)
            ]


@lru_cache(None)
def site():
    t = np.concatenate(
        [
            t
            for n, m, t in triangles("../../../master-round-6/assets/Livingston.glb")
            if "Datum" not in n and n.startswith(
                ("Paths /", "Terrain /", "Streets /", "Facade C / Passage floor")
            )
        ]
    )
    t = t[(t[:, :, 2].max(1) < 39) & (t[:, :, 2].min(1) > 34)]
    t = t[abs(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])[:, 2]) > 1e-8]
    return t, t[:, :, :2].min(1), t[:, :, :2].max(1)


def surface(pts):
    pts = np.asarray(pts)
    t, lo, hi = site()
    t = t[((hi >= pts.min(0) - 0.00002) & (lo <= pts.max(0) + 0.00002)).all(1)]
    out = np.full(len(pts), np.nan)
    for a, b, c in t:
        m = np.stack([b - a, c - a], axis=1)
        uv = (pts - a[:2]) @ np.linalg.inv(m[:2]).T
        hit = (uv.min(1) >= -1e-6) & (uv.sum(1) <= 1 + 1e-6)
        out[hit] = np.fmax(out[hit], a[2] + uv[hit] @ m[2])
    return out


names = {
    36.477: "Court",
    36.51: "West north",
    36.59: "West south",
    37.117: "Access",
    37.415: "Portal east",
    37.37: "Portal west",
}
