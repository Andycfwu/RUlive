"""Generate private, content-addressed mobile terrain. No desktop textures."""

import gzip
import json
import struct
import sys
from pathlib import Path

import numpy as np
from ground import GROUND_PIN, ROAD, TRANSIT, hits, source
from stage import ORIGIN, require, sha, verified

# x/z in MapLibre metres at the existing Livingston anchor. Whole-metre
# roadway samples are independent of the coarser general elevation grid.
X, Z, SIZE = -288, -128, 673
MISSING = -32768
TILE = 112


def category(name, material):
    if name in ROAD:
        return 1
    if material in {"Paint", "Stripe", "RockSite_White"}:
        return 2
    if "Curb" in material:
        return 3
    if material in {"Lawn", "Turf", "Meadow"}:
        return 4
    if material in {"R7_Mulch", "Moss", "Plaza_Soil"}:
        return 5
    if "Brick" in material:
        return 6
    if material in {"Lot", "ApronSouth"}:
        return 7
    if material in {"RockSite_Yellow", "RockSite_Warning"}:
        return 8
    if "Joint" in material or "Grate" in material or "Drain" in material:
        return 9
    if "Walk" in material or "Concrete" in material:
        return 10
    return 11


def grid(parts, road):
    step = 1 if road else 2
    z, x = np.mgrid[Z : Z + SIZE : step, X : X + SIZE : step]
    xy = np.column_stack((x.ravel(), z.ravel()))
    surface = np.concatenate(
        [t for n, _, t in parts if (n in ROAD if road else not n.startswith("Bridge"))]
    )
    i, _, y = hits(surface, xy)
    values = np.full(len(xy), MISSING, dtype="<i2")
    cm = np.rint(100 * y)
    require(np.all(np.abs(cm) < 1000), "Height outside pilot")
    np.maximum.at(values, i, cm.astype("<i2"))
    if road:
        # Do not resolve overlapping road decks by choosing the highest one.
        low = np.full(len(xy), 32767, dtype="<i2")
        np.minimum.at(low, i, cm.astype("<i2"))
        values[values.astype(int) - low > 35] = MISSING
    return values.tobytes()


def compact(t, kinds, x, z):
    # Quantize in the common frame before deduplication. Millimetre heights
    # retain separation between the lane paint and underlying asphalt.
    q = np.rint((t - (x, 0, z)) * [100, 1000, 100])
    require(abs(q).max() < 32767, "Tile overflow")
    points = np.column_stack((q.reshape(-1, 3), kinds.repeat(3))).astype("<i2")
    vertices, idx = np.unique(points, axis=0, return_inverse=True)
    idx = idx.reshape(-1, 3)
    keep = (
        (idx[:, 0] != idx[:, 1]) & (idx[:, 1] != idx[:, 2]) & (idx[:, 2] != idx[:, 0])
    )
    idx = idx[keep]
    require(len(vertices) <= 65535 and len(idx), "Unsupported tile size")
    return (
        struct.pack("<4shhII", b"RUG1", x, z, len(vertices), idx.size)
        + vertices.tobytes()
        + idx.astype("<u2").tobytes()
    )


def stage(root, output):
    require(output.resolve() == output, "Refusing output through symlink")
    output.mkdir(parents=True, exist_ok=True)
    sizes = {}

    def save(data):
        digest = sha(data)
        dest = output / (digest + ".bin")
        if dest.exists():
            verified(dest, digest)
        else:
            with dest.open("xb") as f:
                f.write(data)
        sizes[digest] = len(gzip.compress(data, 6))
        return digest

    parts = list(source(root))
    t = np.concatenate([p for _, _, p in parts])
    kinds = np.concatenate([np.full(len(p), category(n, m)) for n, m, p in parts])
    # Each triangle belongs to exactly one cell. Do not clip thin curbs at
    # boundaries. The culler includes the measured overhang on all four sides.
    centers = np.floor(t.mean(axis=1)[:, [0, 2]] / TILE + 0.5).astype(int) * TILE
    require(np.max(abs(t[:, :, [0, 2]] - centers[:, None])) < TILE / 2 + 10, "Overhang")
    tiles = []
    for x, z in sorted(set(map(tuple, centers.tolist()))):
        mask = (centers[:, 0] == x) & (centers[:, 1] == z)
        tiles.append([x, z, save(compact(t[mask], kinds[mask], x, z))])
    meta = json.dumps(
        {
            "build": GROUND_PIN,
            "origin": ORIGIN,
            "size": SIZE,
            "x": X,
            "z": Z,
            "tile": TILE,
            "tiles": tiles,
        },
        separators=(",", ":"),
    ).encode()
    meta += b" " * (-len(meta) % 4)
    index = save(
        struct.pack("<4sI", b"RUI1", len(meta))
        + meta
        + grid(parts, False)
        + grid(parts, True)
    )
    print(
        json.dumps(
            {
                "index": index,
                "files": len(sizes),
                "gzip": sum(sizes.values()),
                "indexGzip": sizes[index],
                "maxTileGzip": max(sizes[h] for x, z, h in tiles),
            }
        )
    )


if __name__ == "__main__":
    stage(Path(sys.argv[1]), TRANSIT / "public/rulive")
