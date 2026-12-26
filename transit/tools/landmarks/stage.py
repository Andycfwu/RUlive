"""Build the private Livingston map layer from the reviewed RuLive asset set.

Run from transit. The master tree is input only. No source GLBs, textures,
collision data, paths or research notes go into the web release.
"""

import gzip
import hashlib
import json
import math
import struct
import sys
from pathlib import Path

import numpy as np
from pyproj import Transformer

PIN = "00c81be50019f77e4faecca01edd75c9ec1561c09366b08f2155209f043d12b2"
BUILDINGS = (4177, 4178, 4179, 4160, 4176, 4145, 4146, 4147, 4153, 4181)
ORIGIN = (155235, 35, 187849)
ANCHOR = (-74.43821356277195, 40.52538505441245)
WGS84 = Transformer.from_crs(6526, 4326, always_xy=True)
# Express Mercator differences in MapLibre metres at the anchor latitude.
SCALE = 6371008.8 * math.cos(math.radians(ANCHOR[1]))


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def verified(path, digest):
    data = path.read_bytes()
    require(sha(data) == digest, f"Unreviewed input {path.name}")
    return data


def project(xyz, grade):
    """EPSG:6526 grid east, NAVD88 up, negative north to true east/up/south."""
    lon, lat = WGS84.transform(ORIGIN[0] + xyz[:, 0], ORIGIN[2] - xyz[:, 2])
    x = np.radians(lon - ANCHOR[0]) * SCALE
    z = (
        math.asinh(math.tan(math.radians(ANCHOR[1])))
        - np.arcsinh(np.tan(np.radians(lat)))
    ) * SCALE
    # Preserve below-grade skirts. The shader trims them only when the
    # surface is unavailable. Both tiers share their original vertical datum.
    return np.column_stack((x, xyz[:, 1] - grade, z))


def geometry(data):
    """The pinned exterior and distance meshes have a single baked root."""
    magic, version, size, n, kind = struct.unpack_from("<4sIII4s", data)
    require((magic, version, size, kind) == (b"glTF", 2, len(data), b"JSON"), "Bad GLB")
    doc = json.loads(data[20 : 20 + n])
    (node,) = doc["nodes"]
    (mesh,) = doc["meshes"]
    (part,) = mesh["primitives"]
    require(
        node.get("mesh") == 0
        and not set(node).intersection(
            {"translation", "scale", "rotation", "matrix", "skin"}
        )
        and part.get("mode", 4) == 4,
        "Expected baked triangles",
    )

    def array(i, width):
        a = doc["accessors"][i]
        view = doc["bufferViews"][a["bufferView"]]
        dtype = {5126: "<f4", 5121: "u1", 5123: "<u2", 5125: "<u4"}[a["componentType"]]
        require("byteStride" not in view and not a.get("sparse"), "Interleaved source")
        return np.frombuffer(
            data,
            dtype=dtype,
            count=a["count"] * width,
            offset=28 + n + view.get("byteOffset", 0) + a.get("byteOffset", 0),
        ).reshape((-1, width))

    attrs = part["attributes"]
    xyz = array(attrs["POSITION"], 3).astype(float)
    color = attrs["COLOR_0"]
    rgb = array(color, {"VEC3": 3, "VEC4": 4}[doc["accessors"][color]["type"]])[:, :3]
    if rgb.dtype != np.uint8:
        rgb = np.rint(np.clip(rgb, 0, 1) * 255).astype("u1")
    faces = array(part["indices"], 1).ravel()
    require(
        len(rgb) == len(xyz)
        and len(faces) % 3 == 0
        and faces.max() < len(xyz)
        and np.isfinite(xyz).all(),
        "Invalid mesh",
    )
    return xyz, rgb, faces


def pack(number, data, grade, detail=None):
    xyz, rgb, faces = geometry(data)
    points = project(xyz, grade)
    center = np.rint((points.min(axis=0) + points.max(axis=0)) / 2)
    center[1] = 0
    cm = np.rint((points - center) * 100)
    require(np.abs(cm).max() < 32768, "Model exceeds local centimetre range")
    info = {
        "id": number,
        "baseMM": round(grade * 1000),
        "x": int(center[0]),
        "z": int(center[2]),
        "vertices": len(points),
        "indices": len(faces),
    }
    if detail:
        info["detail"] = detail
    # Positions and linear colors are separate for direct WebGL uploads.
    body = cm.astype("<i2").tobytes() + rgb.tobytes()
    body += bytes(-len(body) % 4)
    body += faces.astype("<u2" if len(points) <= 65535 else "<u4").tobytes()
    return info, body + bytes(-len(body) % 4)


def encode(entries):
    header = json.dumps([info for info, _ in entries], separators=(",", ":")).encode()
    header += b" " * (-len(header) % 4)
    return struct.pack("<I", len(header)) + header + b"".join(d for _, d in entries)


def stage(root, out):
    base = root / "master-round-14-5"
    old = root / "master-round-11-5/out"
    receipt = json.loads(verified(base / "proof/master.json", PIN))
    manifest = json.loads(verified(base / "manifest.json", receipt["baseline"]))
    require(
        manifest["grid"]["crs"] == 6526 and tuple(manifest["grid"]["origin"]) == ORIGIN,
        "Grid changed",
    )
    search = json.loads(verified(old / "search.json", manifest["files"]["search.json"]))
    grade = {
        int(r["id"]): r["height"]
        for r in search
        if r["id"].isdigit() and r["available"] and r["campus"] == "livingston"
    }
    asset = {
        (a["id"], a["lod"]): a
        for a in manifest["assets"]
        if a["campus"] == "livingston"
    }
    files = {}

    def preview(key):
        a = receipt["landmarks"][key]
        require(a["sourceHash"] == asset[key, 2]["sha256"], f"Stale {key} preview")
        return verified(
            root / "master-round-12-5/cache" / (a["sha256"] + ".glb"), a["sha256"]
        )

    nearby = []
    for number in BUILDINGS:
        key = f"building:{number}"
        small = asset[key, 0]
        folder = base if small["sha256"] in receipt["variants"] else old
        low = verified(folder / "assets" / (small["sha256"] + ".glb"), small["sha256"])
        high = encode([pack(number, preview(key), grade[number])])
        files[sha(high)] = high
        nearby.append(pack(number, low, grade[number], sha(high)))
    # Keep the independent bridge aligned with the shared ground at the two halls.
    nearby.append(pack(0, preview("bridge:livingston"), grade[4176]))
    index = encode(nearby)
    files[sha(index)] = index
    out.mkdir(parents=True, exist_ok=True)
    for key, data in files.items():
        path = out / (key + ".bin")
        if path.exists():
            verified(path, key)
        else:
            with path.open("xb") as stream:
                stream.write(data)
    print(
        json.dumps(
            {
                "build": PIN[:12],
                "index": sha(index),
                "files": len(files),
                "bytes": sum(map(len, files.values())),
                "indexBytes": len(index),
                "gzipBytes": sum(len(gzip.compress(b, 6)) for b in files.values()),
            }
        )
    )
    return files


if __name__ == "__main__":
    transit = Path(__file__).resolve().parents[2]
    target = transit / "public/rulive"
    require(target.resolve() == target, "Refusing to write through a symlink")
    stage(Path(sys.argv[1]).resolve(), target)
