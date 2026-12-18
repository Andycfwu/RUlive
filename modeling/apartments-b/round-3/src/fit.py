"""Station estimates from EP04. Orientation and height controls, not an as-built elevation."""

import json

import numpy as np
from research import R
from scipy.optimize import least_squares


def project(p, xyz):
    x, y, z, yaw, f, X, Y = p
    a, b, c = np.array(xyz) - p[:3]
    k = np.cos(yaw)
    s = np.sin(yaw)
    return [X + f * (a * s - b * k) / (a * k + b * s), Y - f * c / (a * k + b * s)]


def station(p, pixel):
    x, y, z, yaw, f, x0, y0 = p
    r = (pixel - x0) / f
    s, c = np.sin(yaw), np.cos(yaw)
    return float(x + (c + s * r) * (39.16 - y) / (s - r * c))


def err(p):
    a, b, z, yaw, f, x0, y0 = p
    u = x0 + f * np.tan(yaw)
    v = x0 - f / np.tan(yaw)
    r = []
    # Approximate brick courses, roof and copper head along two vanishing axes.
    for x, y, x1, y1, van in [
        (95, 0, 407, 230, u),
        (0, 489, 409, 538, u),
        (0, 405, 409, 517, u),
        (0, 240, 409, 419, u),
        (413, 456, 659, 425, v),
        (462, 548, 708, 537, v),
    ]:
        r.append((y + (x1 - x) * (y0 - y) / (van - x) - y1) / 5)
    # Anchor the tall corner tightly. Portal and terrace positions constrain pose
    # only weakly because these are interpreted features of the approved scene.
    for q, x, y, sw in [
        ([25.5, 39.13, 61.78], 407, 230, 4),
        ([25.5, 39.13, 40.69], 409, 538, 4),
        ([38.75, 37.16, 40.53], 469, 548, 22),
        ([38.75, 29.64, 40.53], 569, 545, 22),
        ([0.06, 29.85, 36.17], 231, 612, 20),
    ]:
        r.extend((np.array(project(p, q)) - [x, y]) / sw)
    return r + [(z - 36.76) / 0.28, (x0 - 384) / 80, (b - 17) / 5, (a + 16) / 5]


pose = least_squares(err, [-18, 12, 36.8, 0.55, 786, 384, 596]).x
# Source pixels at the heads of the tall lights, before partial tree cover.
heads = [
    (13, 46),
    (61, 91),
    (130, 157),
    (169, 190),
    (210, 230),
    (238, 256),
    (275, 291),
    (300, 315),
    (336, 350),
    (357, 370),
    (386, 398),
]
intervals = [[round(station(pose, x), 2) for x in pair] for pair in heads]
if __name__ == "__main__":
    result = {
        "reference": "EP04",
        "image_px": [768, 960],
        "pose_UVH_yaw_f_cx_cy": pose.tolist(),
        "pixel_edges": heads,
        "fitted_intervals_U_m": intervals,
        "portal_check_px": [project(pose, [38.75, v, 40.53]) for v in (37.16, 29.64)],
        "u_shift_if_camera_V_plus_or_minus_2m": [
            [round(station(pose + [0, dy, 0, 0, 0, 0, 0], x) - station(pose, x), 2) for dy in (-2, 2)]
            for x in (13, 210, 398)
        ],
    }
    (R / "fit.json").write_text(json.dumps(result, indent=2) + "\n")
    print(intervals)
