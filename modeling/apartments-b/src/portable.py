"""Postprocess the static, packed Blender GLB only. No changes to Blender meshes."""

import json
import struct

import numpy as np


class Asset:
    def __init__(self, path):
        raw = path.read_bytes()
        n = struct.unpack_from("<I", raw, 12)[0]
        self.doc = json.loads(raw[20 : 20 + n])
        self.blocks = [
            raw[28 + n + v.get("byteOffset", 0) : 28 + n + v.get("byteOffset", 0) + v["byteLength"]]
            for v in self.doc["bufferViews"]
        ]

    def values(self, index):
        a = self.doc["accessors"][index]
        view = self.doc["bufferViews"][a["bufferView"]]
        width = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        dt = np.dtype({5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[a["componentType"]])
        return np.ndarray(
            (a["count"], width),
            buffer=self.blocks[a["bufferView"]],
            dtype=dt,
            offset=a.get("byteOffset", 0),
            strides=(view.get("byteStride", dt.itemsize * width), dt.itemsize),
        )

    def pack(self):
        d = self.doc
        assert len(d["buffers"]) == 1 and not any(k in d for k in ("animations", "skins"))
        clean_a = []
        clean_v = []
        data = bytearray()

        def block(i):
            chunk = self.blocks[i]
            v = d["bufferViews"][i].copy()
            v.update(byteOffset=len(data), byteLength=len(chunk))
            clean_v.append(v)
            data.extend(chunk)
            data.extend(bytes(-len(data) % 4))
            return len(clean_v) - 1

        lookup = {}

        def accessor(i):
            if i not in lookup:
                a = d["accessors"][i].copy()
                assert "sparse" not in a
                a["bufferView"] = block(a["bufferView"])
                lookup[i] = len(clean_a)
                clean_a.append(a)
            return lookup[i]

        for mesh in d["meshes"]:
            for p in mesh["primitives"]:
                assert "targets" not in p
                p["attributes"] = {k: accessor(v) for k, v in p["attributes"].items()}
                p["indices"] = accessor(p["indices"])
        for image in d["images"]:
            image["bufferView"] = block(image["bufferView"])
        d.update(accessors=clean_a, bufferViews=clean_v, buffers=[{"byteLength": len(data)}])
        header = json.dumps(d, separators=(",", ":")).encode()
        header += b" " * (-len(header) % 4)
        return (
            struct.pack("<4sIII4s", b"glTF", 2, 28 + len(header) + len(data), len(header), b"JSON")
            + header
            + struct.pack("<I4s", len(data), b"BIN\0")
            + data
        )


def unit(a):
    n = np.linalg.norm(a, axis=-1, keepdims=True)
    assert np.min(n) > 1.0e-10
    return a / n


def basis(asset, p):
    ix = asset.values(p["indices"]).reshape(-1, 3)
    xyz, n, uv = [
        asset.values(p["attributes"][key]).astype(float)
        for key in ("POSITION", "NORMAL", "TEXCOORD_0")
    ]
    uv_steps = uv[ix[:, 1:]] - uv[ix[:, :1]]
    assert abs(np.linalg.det(uv_steps)).min() > 1.0e-9
    # Derivatives on each flat panel in the final glTF UV convention.
    deriv = np.linalg.solve(uv_steps, xyz[ix[:, 1:]] - xyz[ix[:, :1]])
    t, b = deriv[:, 0], deriv[:, 1]
    accum = np.zeros_like(n)
    np.add.at(accum, ix, t[:, None, :])
    tangent = unit(accum - n * np.sum(n * accum, axis=1, keepdims=True))
    cross = np.cross(n, tangent)
    w = np.sign((cross[ix] * b[:, None, :]).sum(axis=2))
    signs = np.zeros(len(n))
    signs[ix] = w
    # Blender splits UV islands and hard normals. Never average across
    # a mirrored island or incompatible corner, even with matching XYZ.
    assert np.all(w == signs[ix]) and np.all(abs(signs) == 1)
    assert (tangent[ix] * unit(t)[:, None, :]).sum(axis=-1).min() > 0.9999
    return np.column_stack([tangent, signs]).astype("<f4")


def uses_uv(mat):
    return any(
        k.endswith("Texture") for scope in [mat, mat.get("pbrMetallicRoughness", {})] for k in scope
    )


def prepare(path):
    asset = Asset(path)
    d = asset.doc
    for mesh in d["meshes"]:
        for p in mesh["primitives"]:
            mat = d["materials"][p["material"]]
            a = p["attributes"]
            if not uses_uv(mat):
                a.pop("TEXCOORD_0", None)
            if "normalTexture" not in mat:
                continue
            t = basis(asset, p)
            a["TANGENT"] = len(d["accessors"])
            d["accessors"].append(
                {
                    "bufferView": len(asset.blocks),
                    "componentType": 5126,
                    "count": len(t),
                    "type": "VEC4",
                }
            )
            d["bufferViews"].append({"buffer": 0, "target": 34962})
            asset.blocks.append(t.tobytes())
    return asset.pack()
