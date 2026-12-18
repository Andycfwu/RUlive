from data import *
from scipy.spatial import Delaunay, cKDTree


def read(path, test):
    raw = path.read_bytes()
    n = struct.unpack_from("<I", raw, 12)[0]
    d = json.loads(raw[20 : 20 + n])

    def array(i):
        a = d["accessors"][i]
        b = d["bufferViews"][a["bufferView"]]
        dtype = np.dtype({5126: "<f4", 5123: "<u2", 5125: "<u4"}[a["componentType"]])
        w = {"SCALAR": 1, "VEC3": 3}[a["type"]]
        return np.ndarray(
            (a["count"], w),
            dtype,
            buffer=raw,
            offset=28 + n + b.get("byteOffset", 0) + a.get("byteOffset", 0),
            strides=(b.get("byteStride", w * dtype.itemsize), dtype.itemsize),
        )

    def walk(i, shift):
        ob = d["nodes"][i]
        name = ob.get("name", "")
        if not ob.keys().isdisjoint({"matrix", "rotation", "scale"}):
            raise ValueError(name)
        shift = shift + ob.get("translation", [0, 0, 0])
        if "mesh" in ob and test(name):
            for pr in d["meshes"][ob["mesh"]]["primitives"]:
                t = inv(array(pr["attributes"]["POSITION"]) + shift)[
                    array(pr["indices"]).reshape(-1, 3)
                ]
                yield name, d["materials"][pr["material"]]["name"], t
        for j in ob.get("children", []):
            yield from walk(j, shift)

    for j in d["scenes"][0]["nodes"]:
        yield from walk(j, np.zeros(3))


def actual():
    assert (
        sha(MASTER)
        == "7d65ac3a8071b264e6275d6ec19f15f9a8d9d8ead3442aae6e1536f659527061"
    )
    for n, m, tt in read(
        MASTER,
        lambda k: k.startswith(("Terrain /", "Paths /", "Streets /"))
        and k != "Terrain / Datum",
    ):
        for t in tt[
            ((tt.max(1)[:, :2] > [-36, -39]) & (tt.min(1)[:, :2] < [80, 23])).all(1)
        ]:
            if Polygon(t[:, :2]).area > 1e-8:
                yield (n, t)


def trial():
    # Exclude interior class-2 samples. No fill across long gaps.
    pts = ground[~sh.contains_xy(plan, ground[:, 0], ground[:, 1])]
    t = pts[Delaunay(pts[:, :2]).simplices]
    use = (
        np.linalg.norm(t[:, :, :2] - np.roll(t[:, :, :2], 1, axis=1), axis=2).max(1)
        <= 4.5
    )
    for a in t[use]:
        yield ("USGS preview", a)


class Site:
    def __init__(self, rows):
        self.names, self.faces = zip(*rows)
        self.polys = [Polygon(t[:, :2]) for t in self.faces]
        self.tree = sh.STRtree(self.polys)
        t = np.array(self.faces)
        self.abc = np.linalg.solve(
            np.concatenate((t[:, :, :2], np.ones((len(t), 3, 1))), axis=2),
            t[:, :, 2, None],
        ).reshape(-1, 3)

    def hit(self, p):
        return max(
            (
                (self.abc[i] @ [*p, 1], self.names[i])
                for i in self.tree.query(sh.Point(p), predicate="intersects")
            ),
            default=(None, ""),
        )

    def stats(self, p):
        pieces = []
        pts = []
        for i in self.tree.query(p, predicate="intersects"):
            q = self.polys[i] & p
            pieces.append(q)
            pts.extend(
                (self.abc[i] @ [x, y, 1], x, y) for x, y in sh.get_coordinates(q)
            )
        return (
            max(pts) if pts else (None, None, None),
            sh.union_all(pieces).area / p.area,
        )


if __name__ == "__main__":
    for name, a in [("Master", Site(actual())), ("Trial", Site(trial()))]:
        print(name, len(a.faces))
        for k, (i, x, X, h, l, r, D) in entries.items():
            w = edge(i)
            p = Polygon(
                [w.pos(y, t) for y, t in [(l, -0.28), (l, D), (r, D), (r, -0.28)]]
            )
            print(k, a.stats(p))
            for d in [0, 0.5, D, 2, 3.5]:
                print(
                    d,
                    [
                        round(a.hit(w.pos(z, d))[0] or 0, 3)
                        for z in np.linspace(l, r, 8)
                    ],
                )
        if name == "Master":
            for dist in ("1", "3.5"):
                diffs = []
                mismatches = []
                for r in checks:
                    if r["offset_m"] != dist:
                        continue
                    h, n = a.hit(uv([float(r["sample_E"]), float(r["sample_N"])]))
                    if bool(h) != bool(r["master_H"]):
                        mismatches.append(r["v1"])
                    elif h:
                        diffs.append(abs(h - float(r["master_H"])))
                print(dist, len(diffs), max(diffs), mismatches)
