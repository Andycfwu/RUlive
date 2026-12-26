"""Audit the read-only RuLive 17.5 Livingston ground against transit geometry."""

import argparse
import json
import struct
import subprocess
from pathlib import Path

import numpy as np
import shapely as sh
from pyproj import Transformer
from stage import BUILDINGS, ORIGIN, PIN, project, require, verified

GROUND_PIN = "b5d9de522f7831dad4fcc4c6b06592902e3737efecba5b08786a5ed647cd8d26"
TRANSIT = Path(__file__).resolve().parents[2]
ROAD = {"Streets / Pavement", "Terrain / Fit Asphalt", "Terrain / South Roadway"}


def triangles(data):
    """Decode the baked L0 walk triangles, retaining the exported layer names."""
    magic, version, size, n, kind = struct.unpack_from("<4sIII4s", data)
    require((magic, version, size, kind) == (b"glTF", 2, len(data), b"JSON"), "Bad GLB")
    doc = json.loads(data[20 : 20 + n])

    def array(i, width):
        a = doc["accessors"][i]
        view = doc["bufferViews"][a["bufferView"]]
        require(
            "byteStride" not in view and "sparse" not in a, "Unsupported GLB layout"
        )
        return np.frombuffer(
            data,
            dtype={5126: "<f4", 5125: "<u4", 5123: "<u2"}[a["componentType"]],
            count=width * a["count"],
            offset=28 + n + view.get("byteOffset", 0) + a.get("byteOffset", 0),
        ).reshape(-1, width)

    for node in doc["nodes"]:
        require(
            not set(node) & {"children", "matrix", "rotation", "scale"}, "Moved ground"
        )
        mesh = doc["meshes"][node["mesh"]]
        for part in mesh["primitives"]:
            require(part.get("mode", 4) == 4, "Expected triangle mesh")
            xyz = array(part["attributes"]["POSITION"], 3).astype(float) + node.get(
                "translation", [0, 0, 0]
            )
            idx = array(part["indices"], 1).reshape(-1, 3)
            require(np.isfinite(xyz).all() and idx.max() < len(xyz), "Invalid ground")
            points = project(xyz, 0)
            material = doc["materials"][part["material"]]["name"]
            yield mesh["name"], material, points[idx]


def source(root):
    base = root / "master-round-17-5"
    proof = json.loads(verified(base / "proof/master.json", GROUND_PIN))
    current = json.loads(verified(base / "manifest.json", proof["baseline"]))
    earlier = root / "master-round-14-5"
    receipt = json.loads(verified(earlier / "proof/master.json", PIN))
    old = json.loads(verified(earlier / "manifest.json", receipt["baseline"]))
    require(
        old["grid"]
        == current["grid"]
        == {"crs": 6526, "origin": list(ORIGIN), "size": 250},
        "Incompatible ground datum",
    )
    ids = {f"building:{i}" for i in BUILDINGS} | {"bridge:livingston"}
    for manifest in (current, old):
        hashes = {
            a["id"]: a["sha256"]
            for a in manifest["assets"]
            if a["lod"] == 2 and a["id"] in ids
        }
        require(
            hashes == {i: receipt["landmarks"][i]["sourceHash"] for i in ids},
            "Updated landmark requires registration review",
        )
    rows = {
        (a["id"], a["lod"]): a
        for a in current["assets"]
        if a["campus"] == "livingston" and a["role"] == "walk"
    }
    require(len(rows) == 22, "Expected eleven pairs of ground tiles")
    for (key, lod), a in sorted(rows.items()):
        if lod != 0:
            continue
        require(
            a["confidence"] == "verified"
            and a["source"] == "R8"
            and a["triangles"] == rows[key, 2]["triangles"],
            "Ground tier drift",
        )
        digest = a["sha256"]
        folder = (
            "master-round-15-5"
            if digest in proof["recent"]
            else "master-round-11-5/out"
        )
        data = verified(root / folder / "assets" / (digest + ".glb"), digest)
        count = 0
        for name, material, t in triangles(data):
            count += len(t)
            yield name, material, t
        require(count == a["triangles"], f"Triangle count changed for {key}")


def locations(lonlat):
    east, north = Transformer.from_crs(4326, 6526, always_xy=True).transform(
        *np.array(lonlat).T
    )
    xyz = np.column_stack((east - ORIGIN[0], np.zeros_like(east), ORIGIN[2] - north))
    return project(xyz, 0)[:, [0, 2]]


def hits(t, points):
    """Return every horizontal triangle hit and interpolated relative height."""
    flat = t[:, :, [0, 2]]
    a, b, c = flat.transpose(1, 0, 2)
    u, v = b - a, c - a
    det = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
    index = np.where(np.abs(det) > 1e-8)[0]
    tree = sh.STRtree(sh.polygons(flat[index]))
    i, j = tree.query(sh.points(points), predicate="intersects")
    j = index[j]
    dx, dz = (points[i] - a[j]).T
    first = (dx * v[j, 1] - dz * v[j, 0]) / det[j]
    second = (dz * u[j, 0] - dx * u[j, 1]) / det[j]
    ya, yb, yc = t[j, :, 1].T
    return i, j, ya + (yb - ya) * first + (yc - ya) * second


def check_grid(points, hits_at, heights):
    """Compare the actual browser sampler with direct pavement intersections."""
    values = json.loads(
        subprocess.check_output(
            [
                "node",
                "--experimental-strip-types",
                "--input-type=module",
                "-e",
                """
                import {readFileSync} from 'node:fs';
                import {terrainIndex,decodeTerrain,heightAt} from './app/terrain.ts';
                const bytes = readFileSync('public/rulive/'+terrainIndex+'.bin');
                const {road} = await decodeTerrain(Uint8Array.from(bytes).buffer);
                const points = JSON.parse(readFileSync(0,'utf8'));
                console.log(JSON.stringify(points.map(([x,z])=>heightAt(road,x,z))));
                """,
            ],
            cwd=TRANSIT,
            input=json.dumps(points.tolist()).encode(),
        )
    )
    packed = np.array(values, dtype=float)
    mesh = np.full(len(points), np.nan)
    mesh[hits_at] = heights
    error = np.abs(mesh - packed)
    matched = np.count_nonzero(np.isfinite(error))
    direct = np.count_nonzero(np.isfinite(mesh))
    require(matched >= direct * 0.99, "Road grid coverage changed")
    p95 = np.nanpercentile(error, 95)
    require(p95 < 0.02 and np.nanmax(error) < 0.1, "Recheck packed pavement elevations")
    print(
        f"LX grade: {matched}/{direct} shared samples, p95 absolute difference {p95 * 1000:.1f} mm"
    )


def audit(root, compare=False):
    parts = list(source(root))
    roads = np.concatenate([t for name, _, t in parts if name in ROAD])
    points = locations(
        [
            [-74.438584, 40.525106],
            [-74.43663, 40.524],
            [-74.433567, 40.519863],
            [-74.44055, 40.52315],
        ]
    )
    names = np.concatenate(
        [np.full(len(t), name, dtype=object) for name, _, t in parts]
    )
    i, j, y = hits(np.concatenate([t for _, _, t in parts]), points)
    checks = [
        sorted(
            {
                (names[k], round(h + ORIGIN[1], 3))
                for k, h in zip(j[i == row], y[i == row])
            }
        )
        for row in range(len(points))
    ]
    require(
        checks
        == [
            [("Streets / Pavement", 35.223)],
            [("Paths / Student Center plazas", 36.564)],
            [],
            [("Terrain / Fit Asphalt", 36.267)],
        ],
        f"Recheck controls {checks}",
    )
    print("Plaza, Student Center, Quads, Business School", checks)
    print(len(names), "ground triangles,", len(roads), "road triangles")
    # Ask the app's own decoder for the scheduled LX line. No network or GPS.
    line = subprocess.check_output(
        [
            "node",
            "--experimental-strip-types",
            "--input-type=module",
            "-e",
            (
                "import {pathFor} from './app/geometry.ts';import {routes} from './app/network.ts';"
                "console.log(JSON.stringify(pathFor(routes.find(r=>r.id==='LX').patterns[0].path)))"
            ),
        ],
        cwd=TRANSIT,
    )
    path = locations(json.loads(line))
    dist = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    samples = np.column_stack(
        [np.interp(np.arange(0, dist[-1], 1), dist, d) for d in path.T]
    )
    near = samples[
        (samples[:, 0] > -270)
        & (samples[:, 0] < 360)
        & (samples[:, 1] > -114)
        & (samples[:, 1] < 510)
    ]
    i, _, y = hits(roads, near)
    print(
        f"LX inside local bounds: {len(np.unique(i))}/{len(near)} one-metre samples on road,"
        f" elevations {y.min() + 35:.2f} to {y.max() + 35:.2f} m NAVD88"
    )
    require(
        len(near) > 500 and len(np.unique(i)) >= len(near) * 0.90,
        "Check LX registration",
    )
    if compare:
        check_grid(near, i, y)


if __name__ == "__main__":
    options = argparse.ArgumentParser(description=__doc__)
    options.add_argument("root", type=Path)
    options.add_argument(
        "--check-grid",
        action="store_true",
        help="Check staged road heights against the source triangles",
    )
    args = options.parse_args()
    audit(args.root, args.check_grid)
