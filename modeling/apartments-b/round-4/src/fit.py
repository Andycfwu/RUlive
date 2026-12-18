"""Camera-plane checks from manual picks in owner's original native-pixel coordinates.
Only numeric observations. No screenshot or texture I/O.
"""

import json
import numpy as np
import pyogrio
import shapely as sh
from site_b import BASE, P1, en, street, OFFSET

data = json.loads((BASE / "geometry.json").read_text())["elevations"]
park, court = data["Parking"], data["Court"]
points = np.loadtxt(BASE.parent / "round-3/outer-surface.csv", delimiter=",", skiprows=1)
u, v, h = points.T
outside = points[v > 54.659341 + (u - 1.624255) * 0.026298 / 47.119004]
assert len(outside) == 50
a, b = outside[:, 0].min(), outside[:, 0].max()
mid = (a + b) / 2
osm = json.loads((BASE.parents[2] / "master-round-2/audit/handoff/B-leads.json").read_text())
walk = sh.union_all(sh.from_wkb(pyogrio.raw.read(P1 / "ground/ground.gpkg", layer="ru_walkways")[2]))
slices = []
for y in [58, 59, 60, 64, 65]:
    segment = sh.LineString([en(-32, y), en(-7, y)]) & walk
    x = street(np.c_[sh.get_coordinates(segment) - OFFSET, [0, 0]])[:, 0]
    slices.append([y, *sorted(x), x.mean()])
u0 = park["origin"]


def predicted(u, center=u0):
    x = center - u
    return 1944 + 60.8 * x / (1 - 0.00255 * x)


def projection(obs, expected):
    return dict(
        observed_px=obs,
        projected_px=round(float(expected), 2),
        observed_minus_projected_px=round(float(obs - expected), 2),
    )


# Approximate R3 wall homography. Positive image x points to decreasing U.
parking = {
    "return_count": len(outside),
    "return_U_limits": [a, b],
    "midrange": mid,
    "H_median": np.median(outside[:, 2]),
    "wall_to_farthest_return": float(
        max(outside[:, 1] - (54.659341 + (outside[:, 0] - 1.624255) * 0.026298 / 47.119004))
    ),
    "walk_sections_V_Umin_Umax_Umid": slices,
    "axis_minus_walk_median": u0 - np.median(np.array(slices)[:, -1]),
    "axis_minus_return_midrange": u0 - mid,
    "axis_minus_map": u0 - osm["outer"]["wall_UV_m"][0],
    "extents_outside_6_82m_canopy": {},
}
for name, center in [("retained", u0), ("map", osm["outer"]["wall_UV_m"][0])]:
    parking["extents_outside_6_82m_canopy"][name] = int(sum(abs(outside[:, 0] - center) > 3.41))
px = {}
# P1 approximate native centers. Door meeting line sits between the two pale stiles.
for label, y in [
    ("meeting", 1938.5),
    ("pair_jamb_mid", (1881 + 1995) / 2),
    ("sidelight_mid", (1836 + 2041) / 2),
    ("upper_glass_mid", (1802 + 2088) / 2),
    ("fanlight_mid", (1802 + 2093) / 2),
    ("canopy_mid", (1744 + 2142) / 2),
]:
    px[label] = projection(y, 1944)
for label, x, d in [
    ("stack_left", 1802, -2.4),
    ("stack_right", 2088, 2.4),
    ("front_edge_left", 1744, -3.41),
    ("front_edge_right", 2142, 3.41),
    ("return_corner", 3745, 27.594749),
]:
    px[label] = projection(x, predicted(u0 - d))
parking["horizontal"] = px


# Local height scale fixed by the existing seat and ground-to-brick break.
# Keep projected canopy edges as residuals, since they lie in front of the wall.
def vertical(e, base, brick, edges):
    ppm = (base - brick) / (40.69 - e["main"]["lip"])
    return ppm, {
        key: projection(pixel, base - (height - e["main"]["lip"]) * ppm)
        for key, pixel, height in edges
    }


parking["scale_Y"], parking["vertical"] = vertical(
    park,
    1615,
    1265,
    [
        ("leaf_head", 1462, 37.313),
        ("soffit", 1450, 37.533),
        ("cap", 1402, 38.393),
        ("glass_foot", 1170, 42.255),
    ],
)
# The upper floor breaks converge with height. Interpolate against adjoining sills,
# with a distinct scale above, rather than projecting a street ratio to the roof.
parking["upper_band"] = {
    "lower_edge_px": 514,
    "upper_edge_px": 427,
    "height_px": 87,
    "height_model_m": 1.44,
    "height_using_local_3_22m_pitch_px": round(1.44 * (620 - 427) / 3.22, 2),
}
courtfit = {"axis_minus_map": court["origin"] - osm["court"]["wall_UV_m"][0]}
scale, courtfit["vertical"] = vertical(
    court,
    1256,
    623,
    [
        ("leaf_head", 984, 37.372),
        ("soffit", 958, 37.592),
        ("cap", 851, 38.46),
        ("glass_foot", 460, 42.255),
    ],
)
courtfit["local_px_per_m"] = scale
courtx = lambda x: 1475 + x * scale
courtfit["horizontal"] = {
    k: projection(x, courtx(dx))
    for k, x, dx in [
        ("left_jamb", 1369, -0.945),
        ("right_jamb", 1582, 0.945),
        ("left_glass", 1280, -1.74),
        ("right_glass", 1668, 1.74),
        ("canopy_left", 1212, -2.33),
        ("canopy_right", 1745, 2.33),
        ("louver", 904, -5.12),
    ]
}
for i, (obs, w) in enumerate(zip([674, 2003, 2316], court["windows"], strict=True)):
    courtfit["horizontal"][f"window_{i + 1}"] = projection(obs, courtx(w["u"] - court["origin"]))
(BASE / "fit.json").write_text(json.dumps({"parking": parking, "court": courtfit}, indent=2) + "\n")
