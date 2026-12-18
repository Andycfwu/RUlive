"""All coordinates are Phase 3A U,V and NAVD88 metres. Use PYTHONPATH=src."""

import hashlib
import json

import laspy
import numpy as np
import rasterio
from shapely import Point, Polygon

from portable import Asset
from site_b import BASE, P1, en, rows, street

R = BASE / "round-3"
M = BASE.parents[1] / "master-round-2"
work = BASE / ".work/r3"
work.mkdir(exist_ok=True, parents=True)


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


outline = street(
    [
        [float(r["local_east_m"]), float(r["local_north_m"]), 0]
        for r in rows(P1 / "results/footprint_vertices.csv")
        if r["block"] == "B"
    ]
)[:, :2]


def wall(x, i, j):
    return float(np.interp(x, outline[[i, j], 0], outline[[i, j], 1]))


def inside(u):
    return wall(u, 4, 3)


def outside(u):
    return wall(u, 0, 1) if u < outline[1, 0] else wall(u, 1, 2)


def cloud():
    laser = laspy.read(P1 / "results/plaza.laz")
    p = street(
        laser.xyz[~np.asarray(laser.withheld, dtype=bool)] * (1200 / 3937)
        - np.array([155235, 187849, 35])
    )
    x, y, z = p.T
    q = p[(x > -46) & (x < 27) & (y > 36) & (y < 62) & (z < 44)]
    x, y, z = q.T
    zone = q[(x > -23) & (x < -13) & (y > 53) & (y < 57) & (z > 38.29) & (z < 38.49)]
    plane = zone[zone[:, 1] > np.array([outside(u) for u in zone[:, 0]])]
    assert len(plane) > 20
    court = q[(abs(x + 19.33) < 3) & (y > 37) & (y < 39.26)]
    out = q[(abs(x + 18.84) < 3) & (y > 54.5) & (y < 57) & (z < 35.4)]
    np.savetxt(
        R / "outer-surface.csv",
        zone,
        delimiter=",",
        fmt="%.4f",
        header="U_m,V_m,H_NAVD88_m",
        comments="",
    )
    # Check for a continuous high return at the court lead before inferring a canopy there.
    info = {
        "input": "phase-1a/results/plaza.laz",
        "year": 2023,
        "near_plane_count": len(zone),
        "beyond_wall_count": len(plane),
        "bounds": [plane.min(0).tolist(), plane.max(0).tolist()],
        "median_H": float(np.median(plane[:, 2])),
        "sd_H": float(plane[:, 2].std()),
        "court_near_approach": len(court),
        "court_H_range": [float(court[:, 2].min()), float(court[:, 2].max())],
        "outer_low_returns": len(out),
        "outer_low_median_H": float(np.median(out[:, 2])),
    }
    # Contrast of the shadowed high patch with adjacent strips, no image exported.
    with rasterio.open(P1 / "results/plaza_ortho.tif") as ds:
        assert ds.crs.to_epsg() == 6526
        for v in (55.35, 55.8, 56.55):
            info[f"ortho_meanRGB_V{v}"] = [
                float(
                    np.median(
                        np.array(list(ds.sample([en(u, v) for u in np.arange(a, b, 0.16)])))[
                            :, :3
                        ].mean(axis=1)
                    )
                )
                for a, b in [(-25, -22.5), (-21, -16), (-14, -12)]
            ]
    return info


def terrain():
    a = Asset(M / "assets/RuLive-Master.glb")
    local = []
    for n in a.doc["nodes"]:
        if not n["name"].startswith(
            (
                "Terrain / B ",
                "Terrain / Lot",
                "Streets / Pavement",
                "Streets / Curbs",
                "Streets / Road edges",
                "Facade B / Passage floor",
                "Paths / Paving edges",
                "Paths / B ",
                "Terrain / Planting and lawns",
                "Terrain / Unclassified ground",
                "Paths / Walks and forecourts",
            )
        ):
            continue
        for p in a.doc["meshes"][n["mesh"]]["primitives"]:
            q = a.values(p["attributes"]["POSITION"]) + n.get("translation", [0, 0, 0])
            t = street(q[:, [0, 2, 1]] * [1, -1, 1])[a.values(p["indices"]).reshape(-1, 3)]
            t = t[
                (t[:, :, 0].min(1) < 28)
                & (t[:, :, 0].max(1) > -46)
                & (t[:, :, 1].min(1) < 120)
                & (t[:, :, 1].max(1) > -4)
            ]
            if len(t):
                local.append(t)
    t = np.concatenate(local)
    (work / "terrain.json").write_text(json.dumps(t.reshape(-1, 3).round(5).tolist()))

    def height(x, y):
        c = t[((t[:, :, :2].min(1) < [x, y]) & (t[:, :, :2].max(1) > [x, y])).all(1)]
        return round(
            max(
                [
                    float(
                        np.linalg.solve(np.column_stack([q[:, :2], np.ones(3)]), q[:, 2]) @ [x, y, 1]
                    )
                    for q in c
                    if Polygon(q[:, :2]).covers(Point(x, y))
                ],
                default=-1,
            ),
            4,
        )

    values = [
        (x, inside(x), height(x, inside(x) - 0.08), height(x, inside(x) - 0.35))
        for x in [-19.33, -1.9, 0, 3.3, 4.6, 6.5, 8, 10.8, 12.3, 15.7, 17.6, 21, 24.3]
    ]
    return values, [(x, height(x, outside(x) + 0.08)) for x in (-21, -18.84, -15)]


if __name__ == "__main__":
    assert digest(BASE / "model.glb") == json.loads((M / "sources/revisions.json").read_text())["B"]
    result = cloud()
    result["master_court_u_v_minus8cm_minus35cm"], result["master_outer_u_H_plus8cm"] = terrain()
    result["master"] = digest(M / "assets/RuLive-Master.glb")
    (R / "observations.json").write_text(json.dumps(result, indent=2) + "\n")
    print(result)
