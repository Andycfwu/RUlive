"""Placement and independent comparison data for 4178, SI units."""

import csv
from pathlib import Path

import numpy as np
import pyogrio
import rasterio
import shapely as sh
from scipy import ndimage as ndi

BASE = Path(__file__).resolve().parents[1]
WORK = BASE / ".work"
OUT = BASE / "previews"
P3 = BASE.parents[2] / "phase-3a"
P1 = BASE.parents[2] / "phase-1a"
for path in [WORK, OUT]:
    path.mkdir(exist_ok=True)
C, S = np.cos(np.radians(36.4)), np.sin(np.radians(36.4))
R = np.array([[C, S], [-S, C]])
OFFSET = np.array([155235.0, 187849.0])
ORIGIN = np.array([65.0, -4.0])


def xyz(p):
    a = np.array(p, float)
    a[..., :2] = a[..., :2] @ R.T + ORIGIN
    a[..., 2] -= 35
    return a


def street(pos):
    a = np.array(pos, float)
    a[..., :2] = (a[..., :2] - ORIGIN) @ R
    a[..., 2] += 35
    return a


def en(u, v):
    return (np.array([u, v]) @ R.T) + ORIGIN + OFFSET


def rows(file):
    with file.open() as f:
        return list(csv.DictReader(f))


meta, _, wkb, columns = pyogrio.raw.read(P1 / "results/plaza.gpkg", layer="Rutgers_footprints")
assert meta["crs"] == "EPSG:6526"
(footprint,) = [
    sh.from_wkb(p) for p, k in zip(wkb, columns[list(meta["fields"]).index("block")]) if k == "B"
]
heights = [
    float(r["roof_navd88_m"])
    for r in rows(P1 / "results/roof_sections.csv")
    if r["block"] == "B" and r["building_id"] == "4178"
]
assert heights == [48.506, 55.038, 61.545]
with rasterio.open(P1 / "results/ground_navd88_m.tif") as ds:
    assert ds.crs.to_epsg() == 6526 and ds.res == (1.0, 1.0) and ds.nodata == -9999
    upper = np.array([ds.bounds.left + 0.5, ds.bounds.top - 0.5])
    ground = ds.read(1).astype(float)
    assert ds.bounds.left < footprint.bounds[0] and ds.bounds.right > footprint.bounds[2]
    assert ds.bounds.bottom < footprint.bounds[1] and ds.bounds.top > footprint.bounds[3]
valid = (ground > 30) & (ground < 44)
nearest = ndi.distance_transform_edt(~valid, return_distances=False, return_indices=True)
ground = ndi.gaussian_filter(ndi.median_filter(ground[tuple(nearest)], 3), 1.35)


def grade(u, v):
    x, y = en(u, v) - upper
    return float(ndi.map_coordinates(ground, [[-y], [x]], order=1, mode="nearest")[0])


def locators():
    return {
        r["id"]: ((np.array([float(r["easting"]), float(r["northing"])]) - OFFSET - ORIGIN) @ R)
        .round(4)
        .tolist()
        for r in rows(P1 / "ground/entrances.csv")
        if r["id"] in ("entrances-014", "entrances-015")
    }


if __name__ == "__main__":
    print(footprint.bounds, footprint.area, heights, locators())
    for u in (-52, -46, -35, -30, -24, -13, -8.65, -3, 7, 17, 32, 41, 50):
        print(u, *[round(grade(u, v), 3) for v in (-4.7, -5.7, -6.7)])
