"""Read a master GLB in the Livingston street frame."""

import json, struct, math
from pathlib import Path
import numpy as np

c, s = math.cos(math.radians(36.4)), math.sin(math.radians(36.4))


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
                yield (
                    name,
                    d["materials"][pr["material"]]["name"],
                    uvh[attr(pr["indices"]).reshape(-1, 3)],
                )
        for j in node.get("children", []):
            yield from walk(j, offset)

    for i in d["scenes"][0]["nodes"]:
        yield from walk(i, np.zeros(3))
