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
        n={"SCALAR":1,"VEC2":2,"VEC3":3,"VEC4":4}[a["type"]]
        size=np.dtype(d).itemsize
        return np.ndarray((a["count"],n),dtype=d,buffer=b,
                          offset=v.get("byteOffset",0)+a.get("byteOffset",0),
                          strides=(v.get("byteStride",size*n),size))

    return g, get, b


