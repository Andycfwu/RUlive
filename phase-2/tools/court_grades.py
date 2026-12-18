"""Interior court sections, in Phase 1 street coordinates and absolute NAVD88 meters.

The 2023 cloud resolves narrow retaining edges that are lost when the one-meter
terrain is smoothed. Use the long, quiet bands on either side as grade controls.
"""

import numpy as np
from shapely.geometry import box

FRAMES = {"B": box(-30.6, 9.95, 38.62, 39.04), "C": box(98.08, 9.95, 167.56, 39.28)}
MASK = FRAMES["B"].union(FRAMES["C"])

# A table center is estimated from each cluster of high returns with a ring of
# lower returns. The adjacent walkway measurements establish the leg elevations.
TABLES = {"B": [(34.08, 18.43), (33.96, 22.59)], "C": [(103.36, 23.53), (103.34, 27.36)]}


def b_lawn(p):
    x, y = p.T
    # Interpolate along survey transects. Keep the shallow cross fall at the
    # low end. Do not interpolate over the two distinct terrace risers.
    stations = [-10.3, -6, -2, 3, 10, 18, 23, 25.7]
    near = np.interp(x, stations, [35.10, 35.17, 35.18, 35.15, 35.23, 35.35, 35.47, 35.64])
    mid = np.interp(x, stations, [35.09, 35.20, 35.33, 35.35, 35.40, 35.43, 35.50, 35.60])
    far = np.interp(x, stations, [35.19, 35.35, 35.48, 35.54, 35.53, 35.54, 35.56, 35.59])
    return (
        near + (mid - near) * np.clip((y - 15) / 7, 0, 1) + (far - mid) * np.clip((y - 22) / 7, 0, 1)
    )


def b_grade(p):
    x, y = p.T
    far_walk = np.interp(
        x,
        [-30, -14, -9, -4, 0, 4, 8, 15, 20, 26, 29, 33, 39],
        [34.8, 35.02, 35.34, 35.62, 35.83, 36.04, 36.12, 36.13, 36.23, 36.4, 36.49, 36.42, 36.43],
    )
    plaza = (
        np.interp(x, [-31, -23, -15, -10.3], [34.82, 34.93, 35.02, 35.09])
        + np.clip((24 - y) / 14, 0, 1) * 0.086
    )
    edge = np.where(x < -10.3, plaza, b_lawn(p))
    far = np.clip((y - 27.7) / 4.35, 0, 1)
    z = edge + (far_walk - edge) * far
    # The strip between the lower L-shaped wall and the upper one.
    z = np.where(((x >= 26.5) | (y >= 29.8)) & (x >= 0), 36.112 + 0.018 * np.cos(y / 3), z)
    z = np.where((x <= 10) & (y > 29.8), np.minimum(z, far_walk), z)
    z = np.where((x >= 28.77) | (y >= 31.84), far_walk, z)
    return z + 0.03


def c_line(x):
    return np.minimum(32.07, 30.37 + 0.055 * (x - 108.1))


def c_grade(p):
    x, y = p.T
    terrace = np.interp(
        x,
        [98, 103, 107.8, 108.8, 110.4, 111.1, 116, 125, 133, 140, 150, 157, 167.6],
        [36.44, 36.42, 36.53, 36.98, 37.0, 37.39, 37.40, 37.35, 37.28, 37.30, 37.27, 37.22, 37.07],
    )
    terrace -= 0.06 * np.clip((22 - y) / 8, 0, 1) * np.clip((x - 117) / 9, 0, 1)
    walk = np.interp(
        x,
        [98, 103, 108.2, 111, 118, 125, 128, 150, 159, 167.6],
        [36.44, 36.42, 36.55, 36.65, 36.93, 37.22, 37.29, 37.27, 37.21, 37.07],
    )
    return np.where(y >= c_line(x), walk, terrace) + 0.03


def grade(k, x, y):
    return float((b_grade if k == "B" else c_grade)(np.array([[x, y]]))[0])
