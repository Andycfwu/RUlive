import json, struct, numpy as np


def read(path):
    with open(path, "rb") as f:
        assert f.read(4) == b"glTF"
        f.seek(12)
        g = json.loads(f.read(struct.unpack("<II", f.read(8))[0]))
        b = f.read(struct.unpack("<II", f.read(8))[0])

    def get(i):
        a = g["accessors"][i]
        v = g["bufferViews"][a["bufferView"]]
        d = {5126: "<f4", 5125: "<u4", 5123: "<u2", 5121: "u1"}[a["componentType"]]
        return np.frombuffer(
            b,
            d,
            a["count"] * {"VEC3": 3, "SCALAR": 1, "VEC2": 2}[a["type"]],
            v.get("byteOffset", 0) + a.get("byteOffset", 0),
        ).reshape(a["count"], -1)

    return g, get, b


if __name__ == "__main__":
    from geo import *

    g, get, b = read("../../phase-3a/assets/Livingston-Plaza.glb")
    for n in g["nodes"]:
        if not n["name"].startswith(("Terrain", "Paths", "Facade C / Passage floor")):
            continue
        for p in g["meshes"][n["mesh"]]["primitives"]:
            v = get(p["attributes"]["POSITION"]) + n["translation"]
            u = (v[:, [0, 2]] * [1, -1] - [65, -4]) @ R
            for x, y in [
                (110, -6),
                (129, -6),
                (143, -6),
                (155, -6),
                (164, -6),
                (177, -6),
                (86, 20),
                (86, 40),
                (98, 20),
                (98, 33),
                (155, 9.8),
                (92, 33),
                (155, 2),
            ]:
                d = np.linalg.norm(u - [x, y], axis=1)
                i = d.argmin()
                if d[i] < 1.6:
                    print(n["name"], x, y, round(v[i, 1] + 35, 2), round(d[i], 1))
