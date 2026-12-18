"""Optional refresh of the six local height checks from the full Phase 1A LAZ."""

import json

import laspy
import numpy as np
from terrain import DATA, ROOT, uv

cloud = laspy.read(DATA / "results/plaza.laz")
xyz = cloud.xyz[(cloud.classification == 2) & (cloud.withheld == 0)] * (1200 / 3937)
x, y = uv(xyz[:, :2]).T
z = xyz[:, 2]
windows = {
    "B": {"lawn": (24.4, 25.7), "strip": (27, 28.3), "walk": (29.7, 31.5)},
    "C": {"lawn": (111.55, 113.55), "strip": (108.91, 110.32), "walk": (106, 107.7)},
}
data = {}
for block, zones in windows.items():
    data[block] = {}
    for label, (left, right) in zones.items():
        elevations = z[(x > left) & (x < right) & (y > 19.8) & (y < 26.5)]
        p10, median, p90 = np.percentile(elevations, [10, 50, 90])
        data[block][label] = {
            "street_frame_bounds": [left, 19.8, right, 26.5],
            "class_2_returns": len(elevations),
            "p10": round(float(p10), 4),
            "median_navd88_m": round(float(median), 4),
            "p90": round(float(p90), 4),
        }
(ROOT / "assets/court-samples.json").write_text(json.dumps(data, indent=2) + "\n")
