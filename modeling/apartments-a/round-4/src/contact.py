"""Read triangles without modifying the master or assuming contiguous glTF storage."""

from site_a import *
import json, struct, hashlib

MASTER = Path("../../../master-round-6/assets/Livingston.glb")


def load(path, include):
    raw = Path(path).read_bytes()
    n = struct.unpack_from("<I", raw, 12)[0]
    d = json.loads(raw[20 : 20 + n])

    def attr(i):
        a = d["accessors"][i]
        b = d["bufferViews"][a["bufferView"]]
        t = np.dtype({5126: "<f4", 5123: "<u2", 5125: "<u4"}[a["componentType"]])
        k = {"SCALAR": 1, "VEC3": 3}[a["type"]]
        return np.ndarray(
            (a["count"], k),
            dtype=t,
            buffer=raw,
            offset=28 + n + b.get("byteOffset", 0) + a.get("byteOffset", 0),
            strides=(b.get("byteStride", k * t.itemsize), t.itemsize),
        )

    def walk(i, offset):
        node = d["nodes"][i]
        name = node.get("name", "")
        if "mesh" in node and not include(name):
            return
        assert not set(node) & {"rotation", "scale", "matrix"}, name
        offset = offset + node.get("translation", [0] * 3)
        if "mesh" in node:
            for pr in d["meshes"][node["mesh"]]["primitives"]:
                xyz = attr(pr["attributes"]["POSITION"]) + offset
                x, z, y = xyz.T
                uvh = np.column_stack(
                    [(x - 65) * c + (y - 4) * s, (x - 65) * s - (y - 4) * c, z + 35]
                )
                yield name, d["materials"][pr["material"]]["name"], uvh[
                    attr(pr["indices"]).reshape(-1, 3)
                ]
        for j in node.get("children", []):
            yield from walk(j, offset)

    for i in d["scenes"][0]["nodes"]:
        yield from walk(i, np.zeros(3))


def ground():
    for name, m, t in load(
        MASTER,
        lambda n: n!="Terrain / Datum" and n.startswith(("Terrain /", "Paths /", "Streets /"))
        or n.endswith("Passage floor"),
    ):
        mask = ((t.min(1) < [-69, 14, 39]) & (t.max(1) > [-137, -150, 34])).all(1)
        for tri in t[mask]:
            poly = Polygon(tri[:, :2])
            if poly.area > 1e-7:
                yield name, poly, np.linalg.solve(
                    np.c_[tri[:, :2], np.ones(3)], tri[:, 2]
                )


site = list(ground())
tree = sh.STRtree([p for _, p, _ in site])


def grade(u, v):
    q = sh.Point(u, v)
    return max(
        (site[i][2] @ [u, v, 1], site[i][0])
        for i in tree.query(q, predicate="intersects")
    )


def extrema(poly):
    for i in tree.query(poly, predicate="intersects"):
        n, p, k = site[i]
        pts = sh.get_coordinates(p.intersection(poly))
        for u, v in pts:
            yield (k @ [u, v, 1], u, v, n)


if __name__ == "__main__":
    print(len(site))
    for v in [
        -93,
        -92,
        -91,
        -90.4,
        -90.17,
        -89.8,
        -87,
        -85,
        -83,
        -81,
        -79,
        -77,
        -75,
        -74.35,
        -74,
        -73.6,
        -73,
        -72,
    ]:
        print(
            v,
            " ".join(
                "%3d%s"
                % (round((z - 35) * 1000), "P" if n.startswith("Paths") else " ")
                for z, n in [
                    grade(u, v)
                    for u in [
                        -132,
                        -130.5,
                        -130,
                        -129,
                        -126,
                        -122,
                        -118,
                        -115,
                        -113,
                        -112,
                        -111,
                        -110,
                        -109.55,
                        -109.1,
                        -108.7,
                        -108.5,
                    ]
                ]
            ),
        )
    for p in [
        (-130, -89.8, -110, -74.35),
        (-110, -89.8, -109.53, -74.35),
        (-109.53, -89.8, -109.06, -74.35),
        (-109.06, -89.8, -108.59, -74.35),
        (-130, -90.3, -110, -89.8),
        (-130, -74.35, -110, -73.85),
        (-130.5, -89.8, -130, -74.35),
    ]:
        print(p, max(extrema(box(*p))))
