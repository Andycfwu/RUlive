"""Read high and low sides from the exported triangles at independent sample windows."""

import json

import numpy as np
from court_grades import TABLES


def surface_median(triangles, bounds):
    # Sample a regular XY grid, ignoring the vertical skirts of the patches.
    x1, y1, x2, y2 = bounds
    xy = np.mgrid[x1:x2:9j, y1:y2:21j].reshape(2, -1).T
    tri = np.concatenate(triangles)
    tri = tri[
        (tri[:, :, 0].min(1) <= x2)
        & (tri[:, :, 0].max(1) >= x1)
        & (tri[:, :, 1].min(1) <= y2)
        & (tri[:, :, 1].max(1) >= y1)
    ]
    axes = tri[:, 1:, :2] - tri[:, :1, :2]
    valid = abs(np.linalg.det(axes)) > 1e-7
    tri = tri[valid]
    uv = (xy[None, :, :] - tri[:, :1, :2]) @ np.linalg.inv(axes[valid])
    bary = np.concatenate([1 - uv.sum(2, keepdims=True), uv], axis=2)
    hit = (bary >= -1e-7).all(2)
    assert hit.any(axis=0).all(), "Gap in courtyard surface"
    return float(np.median(np.where(hit, (bary * tri[:, None, :, 2]).sum(2), -np.inf).max(0)))


def check(assets, surfaces, meshes, convert):
    samples = json.loads((assets / "court-samples.json").read_text())
    result = {}
    for k, sections in samples.items():
        measures = {}
        for zone, row in sections.items():
            z = surface_median(surfaces[k], row["street_frame_bounds"])
            reference = row["median_navd88_m"]
            assert abs(z - reference) < 0.09, (k, zone, z, reference)
            measures[zone] = {"model_navd88_m": round(z, 4), "sample_navd88_m": reference}
        for field in ("model_navd88_m", "sample_navd88_m"):
            rise = measures["walk"][field] - measures["lawn"][field]
            assert (rise if k == "B" else -rise) > 0.75
            assert (
                min(measures["lawn"][field], measures["walk"][field])
                < measures["strip"][field]
                < max(measures["lawn"][field], measures["walk"][field])
            )
        for n, center in enumerate(TABLES[k], 1):
            name = f"Furniture / {k} table {n}"
            verts = meshes[name]
            xy = convert(verts[:, :2])
            tab = xy[
                (np.linalg.norm(xy - center, axis=1) < 0.05)
                & (verts[:, 2] > measures["walk"]["model_navd88_m"] + 0.64)
            ]
            assert len(tab) >= 8 and np.linalg.norm(tab.mean(0) - center) < 0.005
        assert f"Terrain / {k} terrace steps" in meshes
        assert f"Terrain / {k} terrace walls" in meshes
        measures["table_groups"] = len(TABLES[k])
        result[k] = measures
    return result
