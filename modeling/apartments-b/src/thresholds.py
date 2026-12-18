"""Compare horizontal B sills with the read-only master walk triangles, in metres."""

import csv
import hashlib
import json
import sys

import numpy as np
from shapely import Point, Polygon

from portable import Asset
from site_b import BASE, WORK, street

MASTER = BASE.parents[1] / "master"
SITE = MASTER / "assets/RuLive-Master.glb"
old = BASE / "candidate-01/model.glb"


def triangles(asset, name, material=None):
    d = asset.doc
    (node,) = [n for n in d["nodes"] if n["name"] == name]
    assert not {"matrix", "scale", "rotation"} & node.keys()
    (p,) = [
        p
        for p in d["meshes"][node["mesh"]]["primitives"]
        if material is None or d["materials"][p["material"]]["name"] == material
    ]
    pts = asset.values(p["attributes"]["POSITION"]) + node["translation"]
    st = street(pts[:, [0, 2, 1]] * [1, -1, 1])
    return st[asset.values(p["indices"]).reshape(-1, 3)]


def plane(tri):
    return np.linalg.solve(np.column_stack([tri[:, :2], np.ones(3)]), tri[:, 2])


def surfaces(asset, u, label):
    cinema = label == "Cinema"
    name = "RUL_B_Cinema_Storefront" if cinema else "RUL_B_Retail_West"

    def find(mat, highest):
        f = triangles(asset, name, mat)
        f = f[
            (abs(f[:, :, 0] - u).max(axis=1) < 1.012)
            & (np.ptp(f[:, :, 2], axis=1) < 0.00001)
            & (f[:, :, 2].max(axis=1) < 35.5)
        ]
        h = (np.max if highest else np.min)(f[:, :, 2])
        return f[abs(f[:, 0, 2] - h) < 0.00001], float(h)

    top, lip = find("RUL_B_Plinth", True)
    base, bottom = find("B_Door" if cinema else "B_Cap", False)
    assert len(top) == 2 and len(base) == 12 and abs(bottom - lip - 0.004) < 0.00001
    return lip, bottom, base


def report():
    site = Asset(SITE)
    walk = triangles(site, "Paths / Walks and forecourts")
    # A temporary reference-only cut for offline threshold views, never attached to B.
    local = walk[
        (walk[:, :, 0].max(1) > -59)
        & (walk[:, :, 0].min(1) < 4)
        & (walk[:, :, 1].max(1) > -16)
        & (walk[:, :, 1].min(1) < 0)
    ]
    (WORK / "walk.json").write_text(json.dumps(local.reshape(-1, 3).tolist()))
    candidates = [Asset(old), Asset(BASE / "model.glb")]
    with (MASTER / "audit/grades.csv").open() as f:
        readings = [r for r in csv.DictReader(f) if r["id"] == "B" and r["where"].endswith(" lip")]
    assert len(readings) == 9
    details = {}
    rows = []
    for label in ["Cinema", "Starbucks", "16 Handles"]:
        refs = sorted(
            [r for r in readings if r["where"] == label + " lip"], key=lambda r: float(r["u"])
        )
        u = float(refs[1]["u"])
        slope = -0.21 / 63.85 if label == "Cinema" else -0.08 / 27.9
        v = -4.47 + (u + 13.2) * slope if label == "Cinema" else -4.42 + (u + 52) * slope
        near = local[
            (local[:, :, 0].max(1) > u - 1.1)
            & (local[:, :, 0].min(1) < u + 1.1)
            & (local[:, :, 1].min(1) < v)
            & (local[:, :, 1].max(1) > v - 0.4)
        ]
        tiles = [(Polygon(t[:, :2]), plane(t)) for t in near if Polygon(t[:, :2]).area > 1.0e-10]

        def grade(x, y, tiles=tiles):
            return max(z @ [x, y, 1.0] for poly, z in tiles if poly.covers(Point(x, y)))

        (l0, h0, b0), (l1, h1, b1) = [surfaces(asset, u, label) for asset in candidates]
        assert np.allclose(b0[:, :, :2], b1[:, :, :2], atol=0.00001)
        # The maximum of piecewise linear pavement over a flat leaf bottom
        # occurs at a vertex of the triangle intersections.
        points = []
        for t in b1:
            leaf = Polygon(t[:, :2])
            covered = 0
            for poly, z in tiles:
                overlap = leaf.intersection(poly)
                if overlap.area > 0:
                    covered += overlap.area
                    points.extend((x, y, z @ [x, y, 1.0]) for x, y in overlap.exterior.coords)
            assert abs(covered - leaf.area) < 1.0e-7
        high = max(p[2] for p in points)
        jambs = []
        heights = []
        positions = [
            ("jamb left", u - 0.97, None),
            ("left", u - 0.8, refs[0]),
            ("center", u, refs[1]),
            ("right", u + 0.8, refs[2]),
            ("jamb right", u + 0.97, None),
        ]
        for position, x, r in positions:
            y = float(r["v"]) if r else v + (x - u) * slope - 0.31
            paving = grade(x, y)
            if position in ("jamb left", "center", "jamb right"):
                jambs.append(paving)
            if r:
                assert (
                    abs(paving - float(r["grade"])) < 0.00001
                    and abs(l0 - float(r["meshTop"])) < 0.00001
                )
                heights.append(paving)
            # At the center meeting gap use the projected bottom edge datum.
            face_y = v + (x - u) * slope - 0.261
            at_face = grade(x, face_y)

            def mm(delta):
                return round(1000 * delta, 3)

            rows.append(
                {
                    "pair": label,
                    "station": position,
                    "u_m": round(x, 6),
                    "v_m": round(y, 6),
                    "lip_grade_m": round(paving, 6),
                    "front_grade_m": round(at_face, 6),
                    "old_lip_mm": mm(l0 - paving),
                    "new_lip_mm": mm(l1 - paving),
                    "old_leaf_mm": mm(h0 - at_face),
                    "new_leaf_mm": mm(h1 - at_face),
                }
            )
        details[label] = {
            "lip_old_m": l0,
            "lip_new_m": l1,
            "bottom_old_m": h0,
            "bottom_new_m": h1,
            "slope_percent": [
                round(100 * (b - a) / width, 5)
                for a, b, width in [
                    (heights[0], heights[1], 0.8),
                    (heights[0], heights[2], 1.6),
                    (heights[1], heights[2], 0.8),
                ]
            ],
            "jamb_slope_percent": [
                round(100 * (jambs[j] - jambs[i]) / ((j - i) * 0.97), 5)
                for i, j in [(0, 1), (0, 2), (1, 2)]
            ],
            "highest_grade_under_leaves_m": high,
            "min_clearance_before_mm": mm(h0 - high),
            "min_clearance_after_mm": mm(h1 - high),
        }
        print(label, details[label])
    if "--probe" in sys.argv:
        return
    assert min(t["min_clearance_after_mm"] for t in details.values()) >= 4
    assert all(r["new_lip_mm"] > 0 for r in rows)
    with (BASE / "thresholds.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (BASE / "clearances.json").write_text(
        json.dumps(
            {
                "master_sha256": hashlib.sha256(SITE.read_bytes()).hexdigest(),
                "slope_order": ["left_to_center", "left_to_right", "center_to_right"],
                "pairs": details,
            },
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    report()
